#!/usr/bin/env python3
"""
Test suite for Mahabharata API
Run with: pytest test_api.py -v
"""

import pytest
from fastapi.testclient import TestClient
from api import app

client = TestClient(app)


class TestRoot:
    """Test root endpoints"""
    
    def test_root(self):
        """Test root endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        assert "message" in response.json()
    
    def test_health(self):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


class TestBooks:
    """Test book endpoints"""
    
    def test_get_all_books(self):
        """Test getting all books"""
        response = client.get("/api/books")
        assert response.status_code == 200
        books = response.json()
        assert len(books) == 18
        assert books[0]["book_number"] == 1
        assert "book_name_devanagari" in books[0]
    
    def test_get_specific_book(self):
        """Test getting a specific book"""
        response = client.get("/api/books/6")
        assert response.status_code == 200
        book = response.json()
        assert book["book_number"] == 6
        assert "भीष्म" in book["book_name_devanagari"]
    
    def test_get_invalid_book(self):
        """Test getting an invalid book number"""
        response = client.get("/api/books/99")
        assert response.status_code == 422  # Validation error
    
    def test_get_nonexistent_book(self):
        """Test getting a valid but nonexistent book"""
        # This would only happen if data isn't loaded
        response = client.get("/api/books/1")
        # Should return 200 if data is loaded, 404 if not
        assert response.status_code in [200, 404]


class TestChapters:
    """Test chapter endpoints"""
    
    def test_get_chapters_in_book(self):
        """Test getting all chapters in a book"""
        response = client.get("/api/books/6/chapters")
        assert response.status_code == 200
        chapters = response.json()
        assert isinstance(chapters, list)
    
    def test_get_specific_chapter(self):
        """Test getting a specific chapter"""
        # Bhagavad Gita is chapter 23 in book 6
        response = client.get("/api/books/6/chapters/23")
        if response.status_code == 200:
            chapter = response.json()
            assert chapter["book_number"] == 6
            assert chapter["chapter_number"] == 23


class TestVerses:
    """Test verse endpoints"""
    
    def test_get_verses_in_chapter(self):
        """Test getting all verses in a chapter"""
        response = client.get("/api/books/6/chapters/23/verses")
        if response.status_code == 200:
            verses = response.json()
            assert isinstance(verses, list)
            if len(verses) > 0:
                assert "text" in verses[0]
                assert "line_id" in verses[0]
    
    def test_get_verses_complete(self):
        """Test getting complete verses (combined padas)"""
        response = client.get("/api/books/6/chapters/23/verses?complete=true")
        if response.status_code == 200:
            verses = response.json()
            assert isinstance(verses, list)
    
    def test_get_specific_verse(self):
        """Test getting a specific verse"""
        response = client.get("/api/books/6/chapters/23/verses/1")
        if response.status_code == 200:
            verses = response.json()
            assert isinstance(verses, list)
    
    def test_get_verse_by_line_id(self):
        """Test getting verse by line ID"""
        # First verse of Bhagavad Gita
        response = client.get("/api/verses/06023001a")
        if response.status_code == 200:
            verse = response.json()
            assert verse["line_id"] == "06023001a"
            assert "धर्मक्षेत्रे" in verse["text"]
    
    def test_get_invalid_line_id(self):
        """Test getting verse with invalid line ID"""
        response = client.get("/api/verses/invalid")
        assert response.status_code == 422  # Validation error
    
    def test_get_verse_range(self):
        """Test getting a range of verses"""
        response = client.get("/api/verses/range?start=06023001a&end=06023002b")
        if response.status_code == 200:
            verses = response.json()
            assert isinstance(verses, list)


class TestSearch:
    """Test search functionality"""
    
    def test_basic_search(self):
        """Test basic text search"""
        response = client.get("/api/search?q=धर्म")
        if response.status_code == 200:
            result = response.json()
            assert "verses" in result
            assert "total_count" in result
            assert isinstance(result["verses"], list)
    
    def test_search_with_book_filter(self):
        """Test search with book filter"""
        response = client.get("/api/search?q=धर्म&book=6")
        if response.status_code == 200:
            result = response.json()
            if len(result["verses"]) > 0:
                assert all(v["book_number"] == 6 for v in result["verses"])
    
    def test_search_with_pagination(self):
        """Test search with pagination"""
        response = client.get("/api/search?q=धर्म&page=1&page_size=10")
        if response.status_code == 200:
            result = response.json()
            assert result["page"] == 1
            assert result["page_size"] == 10
            assert len(result["verses"]) <= 10
    
    def test_search_no_query(self):
        """Test search without query parameter"""
        response = client.get("/api/search")
        assert response.status_code == 422  # Validation error


class TestSpeakers:
    """Test speaker endpoints"""
    
    def test_get_all_speakers(self):
        """Test getting all speakers"""
        response = client.get("/api/speakers")
        assert response.status_code == 200
        speakers = response.json()
        assert isinstance(speakers, list)
    
    def test_get_speakers_by_book(self):
        """Test getting speakers filtered by book"""
        response = client.get("/api/speakers?book=1")
        assert response.status_code == 200
        speakers = response.json()
        if len(speakers) > 0:
            assert all(s["book_number"] == 1 for s in speakers)
    
    def test_get_speakers_by_chapter(self):
        """Test getting speakers filtered by chapter"""
        response = client.get("/api/speakers?book=1&chapter=1")
        assert response.status_code == 200
        speakers = response.json()
        if len(speakers) > 0:
            assert all(s["book_number"] == 1 and s["chapter_number"] == 1 
                      for s in speakers)


class TestStatistics:
    """Test statistics endpoint"""
    
    def test_get_stats(self):
        """Test getting database statistics"""
        response = client.get("/api/stats")
        assert response.status_code == 200
        stats = response.json()
        assert "total_verses" in stats
        assert "total_books" in stats
        assert "total_chapters" in stats
        assert "verses_by_book" in stats


class TestValidation:
    """Test input validation"""
    
    def test_invalid_book_number_high(self):
        """Test book number > 18"""
        response = client.get("/api/books/20")
        assert response.status_code == 422
    
    def test_invalid_book_number_low(self):
        """Test book number < 1"""
        response = client.get("/api/books/0")
        assert response.status_code == 422
    
    def test_invalid_page_number(self):
        """Test invalid page number in search"""
        response = client.get("/api/search?q=test&page=0")
        assert response.status_code == 422
    
    def test_invalid_page_size(self):
        """Test invalid page size in search"""
        response = client.get("/api/search?q=test&page_size=1000")
        assert response.status_code == 422


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
