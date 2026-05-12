from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .services import RagService
from django.shortcuts import render

# Initialize service once to avoid reloading model on every request
rag_service = RagService()

def chat_page(request):
    return render(request, 'chat.html')


class ChatView(APIView):
    def post(self, request):
        user_query = request.data.get("query")
        
        if not user_query:
            return Response({"error": "No query provided"}, status=status.HTTP_400_BAD_REQUEST)
        
        result = rag_service.query(user_query)
        return Response(result, status=status.HTTP_200_OK)


