#!/usr/bin/env python3
"""
Sample client script demonstrating Mahabharata API usage
"""

import requests
import json
from typing import Optional


class MahabharataClient:
    """Client for the Mahabharata API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
    
    def get_books(self):
        """Get all books"""
        response = requests.get(f"{self.base_url}/api/books")
        response.raise_for_status()
        return response.json()
    
    def get_book(self, book_number: int):
        """Get a specific book"""
        response = requests.get(f"{self.base_url}/api/books/{book_number}")
        response.raise_for_status()
        return response.json()
    
    def get_chapters(self, book_number: int):
        """Get all chapters in a book"""
        response = requests.get(f"{self.base_url}/api/books/{book_number}/chapters")
        response.raise_for_status()
        return response.json()
    
    def get_verses(self, book_number: int, chapter_number: int, complete: bool = False):
        """Get all verses in a chapter"""
        url = f"{self.base_url}/api/books/{book_number}/chapters/{chapter_number}/verses"
        params = {"complete": complete} if complete else {}
        response = requests.get(url, params=params)
        response.raise_for_status()
        return response.json()
    
    def get_verse_by_id(self, line_id: str):
        """Get a verse by its line ID"""
        response = requests.get(f"{self.base_url}/api/verses/{line_id}")
        response.raise_for_status()
        return response.json()
    
    def search(self, query: str, book: Optional[int] = None, 
               chapter: Optional[int] = None, page: int = 1, page_size: int = 20):
        """Search for verses"""
        params = {
            "q": query,
            "page": page,
            "page_size": page_size
        }
        if book:
            params["book"] = book
        if chapter:
            params["chapter"] = chapter
        
        response = requests.get(f"{self.base_url}/api/search", params=params)
        response.raise_for_status()
        return response.json()
    
    def get_stats(self):
        """Get database statistics"""
        response = requests.get(f"{self.base_url}/api/stats")
        response.raise_for_status()
        return response.json()


def example_1_get_bhagavad_gita():
    """Example: Get the complete Bhagavad Gita"""
    print("\n" + "="*70)
    print("EXAMPLE 1: Get the Bhagavad Gita (Book 6, Chapter 23)")
    print("="*70)
    
    client = MahabharataClient()
    
    # Get verses from Bhagavad Gita
    verses = client.get_verses(6, 23, complete=True)
    
    print(f"\nBhagavad Gita has {len(verses)} verses\n")
    print("First 3 verses:")
    print("-" * 70)
    
    for verse in verses[:3]:
        print(f"Verse {verse['verse_number']}: {verse['full_verse']}")
        print()


def example_2_search_dharma():
    """Example: Search for verses containing 'धर्म'"""
    print("\n" + "="*70)
    print("EXAMPLE 2: Search for verses containing 'धर्म'")
    print("="*70)
    
    client = MahabharataClient()
    
    # Search for धर्म in Book 6 (Bhishma Parva)
    results = client.search("धर्म", book=6, page_size=5)
    
    print(f"\nFound {results['total_count']} verses containing 'धर्म' in Book 6")
    print(f"Showing first {len(results['verses'])} results:\n")
    
    for verse in results['verses']:
        print(f"{verse['line_id']}: {verse['text']}")
        print(f"  (Book {verse['book_number']}, Chapter {verse['chapter_number']}, "
              f"Verse {verse['verse_number']})")
        print()


def example_3_get_famous_verse():
    """Example: Get a famous verse by line ID"""
    print("\n" + "="*70)
    print("EXAMPLE 3: Get the first verse of the Bhagavad Gita")
    print("="*70)
    
    client = MahabharataClient()
    
    # Get the famous first verse: धर्मक्षेत्रे कुरुक्षेत्रे...
    verse_a = client.get_verse_by_id("06023001a")
    verse_b = client.get_verse_by_id("06023001b")
    
    print(f"\nLine ID: {verse_a['line_id']}")
    print(f"Full verse: {verse_a['text']} {verse_b['text']}")
    print(f"Metre: {verse_a['metre_type']}")


def example_4_list_all_books():
    """Example: List all 18 books"""
    print("\n" + "="*70)
    print("EXAMPLE 4: List all 18 Parvas (Books) of the Mahabharata")
    print("="*70)
    
    client = MahabharataClient()
    
    books = client.get_books()
    
    print(f"\n{'#':<4} {'Devanagari':<25} {'English':<35} {'Chapters':<10} {'Verses':<10}")
    print("-" * 95)
    
    for book in books:
        print(f"{book['book_number']:<4} "
              f"{book['book_name_devanagari']:<25} "
              f"{book['book_name_english']:<35} "
              f"{book['total_chapters']:<10} "
              f"{book['total_verses']:<10}")


def example_5_database_stats():
    """Example: Get database statistics"""
    print("\n" + "="*70)
    print("EXAMPLE 5: Database Statistics")
    print("="*70)
    
    client = MahabharataClient()
    
    stats = client.get_stats()
    
    print(f"\nTotal Verses: {stats['total_verses']:,}")
    print(f"Total Books: {stats['total_books']}")
    print(f"Total Chapters: {stats['total_chapters']}")
    
    print("\nTop 5 books by verse count:")
    print("-" * 70)
    
    verses_by_book = sorted(stats['verses_by_book'], 
                           key=lambda x: x['verse_count'], 
                           reverse=True)[:5]
    
    for book in verses_by_book:
        print(f"{book['book_number']:2}. {book['book_name_transliterated']:<30} "
              f"{book['verse_count']:,} verses")


def example_6_search_and_context():
    """Example: Search and get context around found verses"""
    print("\n" + "="*70)
    print("EXAMPLE 6: Search with Context")
    print("="*70)
    
    client = MahabharataClient()
    
    # Search for कर्म (karma)
    results = client.search("कर्म", book=6, chapter=23, page_size=1)
    
    if results['verses']:
        verse = results['verses'][0]
        print(f"\nFound verse containing 'कर्म':")
        print(f"Location: Book {verse['book_number']}, Chapter {verse['chapter_number']}, "
              f"Verse {verse['verse_number']}")
        print(f"Text: {verse['text']}")
        
        # Get surrounding verses for context
        chapter_verses = client.get_verses(verse['book_number'], 
                                          verse['chapter_number'], 
                                          complete=True)
        
        print(f"\nContext (verses around it):")
        print("-" * 70)
        
        # Show 2 verses before and after
        for v in chapter_verses:
            if abs(v['verse_number'] - verse['verse_number']) <= 2:
                marker = ">>>" if v['verse_number'] == verse['verse_number'] else "   "
                print(f"{marker} Verse {v['verse_number']}: {v['full_verse'][:80]}...")


def main():
    """Run all examples"""
    print("\n" + "="*70)
    print("MAHABHARATA API - CLIENT EXAMPLES")
    print("="*70)
    print("\nMake sure the API is running at http://localhost:8000")
    print("And the database is loaded with Mahabharata text")
    
    try:
        # Check if API is running
        client = MahabharataClient()
        response = requests.get(f"{client.base_url}/health", timeout=2)
        response.raise_for_status()
        
        # Run examples
        example_1_get_bhagavad_gita()
        example_2_search_dharma()
        example_3_get_famous_verse()
        example_4_list_all_books()
        example_5_database_stats()
        example_6_search_and_context()
        
        print("\n" + "="*70)
        print("All examples completed successfully!")
        print("="*70 + "\n")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to API at http://localhost:8000")
        print("Please make sure the API is running:")
        print("  uvicorn api:app --reload")
        print("\nOr with Docker:")
        print("  docker-compose up")
    
    except requests.exceptions.HTTPError as e:
        print(f"\n❌ HTTP ERROR: {e}")
        print("The API returned an error. Make sure the database is loaded with data:")
        print("  python parser.py load")
    
    except Exception as e:
        print(f"\n❌ ERROR: {e}")


if __name__ == "__main__":
    main()
