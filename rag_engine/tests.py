"""tests.py - Contains unit tests for the RAG engine's API endpoints.
This test suite uses Django's APITestCase to verify the functionality of the ChatView API endpoint.
The tests cover:
1. Handling of POST requests without a query (should return 400 Bad Request).
2. Handling of POST requests with a valid query (should return 200 OK and include an answer and duration).
Make sure to run these tests using Django's test runner to ensure the integrity of your RAG engine's API before deployment.
Example command to run tests:  
python manage.py test rag_engine.tests
docker compose exec web python manage.py test rag_engine.tests
"""
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch

class ChatViewTestCase(APITestCase):
    """Test suite for the ChatView API endpoint."""

    def setUp(self):
        # Define the API endpoint URL (Update 'chat-api' to match your urls.py name pattern)
        self.url = reverse('chat') 

    def test_post_request_without_query_returns_400(self):
        """Verifies that sending an empty payload returns a Bad Request status."""
        data = {}
        response = self.client.post(self.url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertEqual(response.data["error"], "No query provided")

    @patch('rag_engine.services.RagService.query')
    def test_post_request_with_valid_query_returns_200(self, mock_query):
        """Verifies successful retrieval processing along with performance duration tracking."""
        # 1. Setup mock response returned by the RagService
        mock_query.return_value = {
            "answer": "According to Section 33 of the Nigerian Constitution, every person has a right to life.",
            "sources": ["Section 33"],
            "source_documents": [],
            "retrieved_contexts": ["Every person has a right to life..."]
        }

        # 2. Fire the mock POST request
        data = {"query": "What does the constitution say about the right to life?"}
        response = self.client.post(self.url, data, format='json')

        # 3. Assertions
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("answer", response.data)
        self.assertIn("duration", response.data)
        self.assertIsInstance(response.data["duration"], float)
        
        # Verify our mock service method was hit exactly once with user query text
        mock_query.assert_called_once_with("What does the constitution say about the right to life?")
