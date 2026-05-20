"""
This module defines the RagService class, which encapsulates the logic for querying the RAG system.
The RagService class initializes the necessary components for retrieval and generation, including:
1. Embeddings: Uses the same HuggingFace model as the ingest phase to ensure consistency.
2. Vector Store: Loads the existing ChromaDB vector store created during ingestion.
3. Language Model: Initializes the Ollama chat model for generating responses.  
4. Custom Prompt: Defines a system prompt to guide the LLM in providing accurate and context-aware answers based on the retrieved sections.
The query method takes a user query, retrieves relevant sections from the vector store, and generates a response using the LLM. It also extracts and returns the source sections for transparency.
Make sure to have the ChromaDB vector store set up and the Ollama model running before using this service.
"""

import logging
import os
import json
from dotenv import load_dotenv
from huggingface_hub import login
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import ChatOllama
from langchain_classic.chains.retrieval_qa.base import RetrievalQA
from langchain_core.prompts import PromptTemplate
from huggingface_hub import login
from langchain_groq import ChatGroq 

logger = logging.getLogger(__name__)
OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

class RagService:
    """Service class for handling RAG queries against the Nigerian Constitution."""
    def __init__(self):
        # 1. Setup Embeddings (Must match Phase 1)
        load_dotenv(override=True)
        hf_api_token = os.getenv('HF_API_TOKEN')
        if hf_api_token:
            login(token=hf_api_token)
        else:
            logger.warning("HF_API_TOKEN not found in environment variables. Embeddings may fail.")
        
        # this will now use authenticated session
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        
        # 2. Load the existing Vector Store
        self.vectorstore = Chroma(
            persist_directory="chroma_db", 
            embedding_function=self.embeddings
        )
        
        # 3. Initialize Ollama
        # other llm code options: ChatOpenAI, ChatAnthropic, etc. depending on your setup
        # self.llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
        # self.llm = ChatAnthropic(model="claude-2", temperature=0)
        # self.llm = ChatOllama(model="llama3", temperature=0, base_url=OLLAMA_URL)
        self.llm = ChatGroq(
            model=os.getenv("GROQ_LLM_MODEL", "llama-3.1-8b-instant"),
            temperature=0,
            timeout=30,
            max_retries=2
        )
        

        # 4. Custom System Prompt for Legal Precision
        template = """You are a legal expert on the Nigerian Constitution. 
        Use the following pieces of retrieved context to answer the question. 
        If the answer isn't in the context, say you don't know—do not make up laws.
        
        Context: {context}
        Question: {question}
        
        Answer:"""
        self.QA_PROMPT = PromptTemplate.from_template(template)

    def query(self, user_query: str):
        """Processes a user query by retrieving relevant sections and generating a response."""
        try:
            # Setup the chain
            qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vectorstore.as_retriever(search_kwargs={"k": 8}),
                return_source_documents=True,
                chain_type_kwargs={"prompt": self.QA_PROMPT}
            )
            
            # Using .invoke() as per modern LangChain standards
            response = qa_chain.invoke({"query": user_query}, config={"timeout": 30})
            
            # Extract metadata for the UI
            sources = [doc.metadata.get("section") for doc in response["source_documents"]]
            
            # CRITICAL: Return everything the Evaluator needs
            return {
                "answer": response["result"],
                "sources": list(set(sources)),
                "source_documents": response["source_documents"],  # <--- Added for Evaluator
                "retrieved_contexts": [doc.page_content for doc in response["source_documents"]] # <--- Added for Evaluator
            }
        except Exception as e:
            logger.error(f"RAG Query Error: {e}")
            return {"error": str(e)}
        
    def query_stream(self, user_query: str):
        """Streams responses token-by-token along with metadata as JSON chunks."""
        try:
            # Note: Changed k from 10 to 4. Reading 10 constitutional sections 
            # takes too long for the LLM attention mechanism and causes massive lag.
            retriever = self.vectorstore.as_retriever(search_kwargs={"k": 4})
            
            # Step 1: Immediately fetch documents from the Vector DB
            docs = retriever.invoke(user_query)
            sources = list(set([doc.metadata.get("section") for doc in docs]))
            
            # Step 2: Send metadata block down the stream first so UI can use it
            metadata_payload = {
                "type": "metadata",
                "sources": sources,
                "retrieved_contexts": [doc.page_content for doc in docs]
            }
            yield json.dumps(metadata_payload) + "\n"
            
            # Step 3: Format context and link it to the streaming prompt
            context_text = "\n\n".join([doc.page_content for doc in docs])
            
            # Format the prompt manually
            formatted_prompt = self.QA_PROMPT.format(context=context_text, question=user_query)
            
            # Step 4: Stream the raw text chunks directly from the Ollama model
            for chunk in self.llm.stream(formatted_prompt):
                token_payload = {
                    "type": "token",
                    "text": chunk.content
                }
                yield json.dumps(token_payload) + "\n"
                
        except Exception as e:
            logger.error(f"RAG Stream Error: {e}")
            yield json.dumps({"type": "error", "error": str(e)}) + "\n"
        

