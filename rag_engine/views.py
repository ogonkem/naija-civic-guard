import time
from django.http import StreamingHttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .services import RagService
from django.shortcuts import render

# Initialize service once to avoid reloading model on every request
rag_service = RagService()

def chat_page(request):
    """Renders the chat interface for user interaction with the RAG engine."""
    return render(request, 'chat.html')


class ChatView(APIView):
    """API endpoint for handling chat queries to the RAG engine."""
    def post(self, request):
        """Handles user queries and returns responses from the RAG engine."""
        user_query = request.data.get("query")
        
        if not user_query:
            return Response({"error": "No query provided"}, status=status.HTTP_400_BAD_REQUEST)
        
        # Start timer for performance monitoring
        start_time = time.time()
        
        result = rag_service.query(user_query)
        
        # Calculate duration
        duration = time.time() - start_time
        
        # Add duration to the result
        if isinstance(result, dict):
            result["duration"] = round(duration, 4)  # Round to 4 decimal places 
            
        return Response(result, status=status.HTTP_200_OK)
    # def post(self, request):
    #     """Handles user queries and streams JSON string responses."""
    #     user_query = request.data.get("query")
        
    #     if not user_query:
    #         return Response({"error": "No query provided"}, status=status.HTTP_400_BAD_REQUEST)

    #     # 1. Fetch the data stream generator from your service
    #     response_generator = rag_service.query_stream(user_query)
        
    #     # 2. Return a streaming response with the correct SSE (Server-Sent Events) content type
    #     response = StreamingHttpResponse(
    #         response_generator, 
    #         content_type="text/event-stream"
    #     )
        
    #     # 3. Disable browser buffering so tokens appear immediately
    #     response['X-Accel-Buffering'] = 'no'
    #     response['Cache-Control'] = 'no-cache'
        
    #     return response


