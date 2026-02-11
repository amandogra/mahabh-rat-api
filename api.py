#!/usr/bin/env python3
"""
Mahabharata REST API
FastAPI application to query the Mahabharata database
"""

from fastapi import FastAPI, HTTPException, Query, Path
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from contextlib import contextmanager


# Pydantic models for API responses
class VerseModel(BaseModel):
    id: int
    line_id: str
    book_number: int
    chapter_number: int
    verse_number: int
    pada: str
    text: str
    is_prose: bool
    is_header: bool
    has_semicolon: bool
    metre_type: Optional[str] = None

    class Config:
        from_attributes = True


class CompleteVerseModel(BaseModel):
    book_number: int
    chapter_number: int
    verse_number: int
    full_verse: str
    is_prose: bool
    metre_type: Optional[str] = None


class ChapterModel(BaseModel):
    id: int
    book_number: int
    chapter_number: int
    chapter_name_devanagari: Optional[str] = None
    chapter_name_transliterated: Optional[str] = None
    total_verses: int


class BookModel(BaseModel):
    book_number: int
    book_name_devanagari: str
    book_name_transliterated: str
    book_name_english: str
    total_chapters: int
    total_verses: int
    description: Optional[str] = None


class SpeakerModel(BaseModel):
    id: int
    line_id: str
    book_number: int
    chapter_number: int
    verse_number: int
    speaker_name: str


class SearchResult(BaseModel):
    verses: List[VerseModel]
    total_count: int
    page: int
    page_size: int


# Database configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'mahabharata'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'your_password_here'),
    'port': os.getenv('DB_PORT', 5432)
}


# Database connection manager
@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
        yield conn
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    finally:
        if conn:
            conn.close()


# FastAPI app
app = FastAPI(
    title="Mahabharata API",
    description="REST API for querying the Mahabharata in Devanagari",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Root endpoint
@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "Mahabharata API",
        "version": "1.0.0",
        "endpoints": {
            "books": "/api/books",
            "search": "/api/search",
            "documentation": "/docs"
        }
    }


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail="Service unavailable")


# Books endpoints
@app.get("/api/books", response_model=List[BookModel])
async def get_books():
    """Get all books (Parvas) of the Mahabharata"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT book_number, book_name_devanagari, book_name_transliterated, 
                   book_name_english, total_chapters, total_verses, description
            FROM books
            ORDER BY book_number
        """)
        books = cursor.fetchall()
        return books


@app.get("/api/books/{book_number}", response_model=BookModel)
async def get_book(book_number: int = Path(..., ge=1, le=18)):
    """Get a specific book by number"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT book_number, book_name_devanagari, book_name_transliterated, 
                   book_name_english, total_chapters, total_verses, description
            FROM books
            WHERE book_number = %s
        """, (book_number,))
        book = cursor.fetchone()
        
        if not book:
            raise HTTPException(status_code=404, detail=f"Book {book_number} not found")
        
        return book


# Chapters endpoints
@app.get("/api/books/{book_number}/chapters", response_model=List[ChapterModel])
async def get_chapters(book_number: int = Path(..., ge=1, le=18)):
    """Get all chapters in a book"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, book_number, chapter_number, chapter_name_devanagari,
                   chapter_name_transliterated, total_verses
            FROM chapters
            WHERE book_number = %s
            ORDER BY chapter_number
        """, (book_number,))
        chapters = cursor.fetchall()
        
        return chapters


@app.get("/api/books/{book_number}/chapters/{chapter_number}", response_model=ChapterModel)
async def get_chapter(
    book_number: int = Path(..., ge=1, le=18),
    chapter_number: int = Path(..., ge=1)
):
    """Get a specific chapter"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, book_number, chapter_number, chapter_name_devanagari,
                   chapter_name_transliterated, total_verses
            FROM chapters
            WHERE book_number = %s AND chapter_number = %s
        """, (book_number, chapter_number))
        chapter = cursor.fetchone()
        
        if not chapter:
            raise HTTPException(
                status_code=404, 
                detail=f"Chapter {chapter_number} not found in Book {book_number}"
            )
        
        return chapter


# Verses endpoints
@app.get("/api/books/{book_number}/chapters/{chapter_number}/verses", 
         response_model=List[VerseModel])
async def get_verses_in_chapter(
    book_number: int = Path(..., ge=1, le=18),
    chapter_number: int = Path(..., ge=1),
    complete: bool = Query(False, description="Return complete verses (both padas combined)")
):
    """Get all verses in a chapter"""
    
    if complete:
        # Return complete verses (combined padas)
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT book_number, chapter_number, verse_number, full_verse, 
                       is_prose, metre_type
                FROM complete_verses
                WHERE book_number = %s AND chapter_number = %s
                ORDER BY verse_number
            """, (book_number, chapter_number))
            verses = cursor.fetchall()
            return verses
    else:
        # Return individual padas
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, line_id, book_number, chapter_number, verse_number, pada,
                       text, is_prose, is_header, has_semicolon, metre_type
                FROM verses
                WHERE book_number = %s AND chapter_number = %s AND is_header = false
                ORDER BY verse_number, pada
            """, (book_number, chapter_number))
            verses = cursor.fetchall()
            return verses


@app.get("/api/books/{book_number}/chapters/{chapter_number}/verses/{verse_number}",
         response_model=List[VerseModel])
async def get_verse(
    book_number: int = Path(..., ge=1, le=18),
    chapter_number: int = Path(..., ge=1),
    verse_number: int = Path(..., ge=1)
):
    """Get a specific verse (all padas)"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, line_id, book_number, chapter_number, verse_number, pada,
                   text, is_prose, is_header, has_semicolon, metre_type
            FROM verses
            WHERE book_number = %s AND chapter_number = %s AND verse_number = %s
            ORDER BY pada
        """, (book_number, chapter_number, verse_number))
        verses = cursor.fetchall()
        
        if not verses:
            raise HTTPException(
                status_code=404,
                detail=f"Verse {verse_number} not found in Book {book_number}, Chapter {chapter_number}"
            )
        
        return verses


@app.get("/api/verses/{line_id}", response_model=VerseModel)
async def get_verse_by_line_id(line_id: str = Path(..., min_length=9, max_length=9)):
    """Get a verse by its line ID (e.g., '06023001a')"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, line_id, book_number, chapter_number, verse_number, pada,
                   text, is_prose, is_header, has_semicolon, metre_type
            FROM verses
            WHERE line_id = %s
        """, (line_id,))
        verse = cursor.fetchone()
        
        if not verse:
            raise HTTPException(status_code=404, detail=f"Verse with line_id '{line_id}' not found")
        
        return verse


# Search endpoint
@app.get("/api/search", response_model=SearchResult)
async def search_verses(
    q: str = Query(..., min_length=1, description="Search query in Devanagari"),
    book: Optional[int] = Query(None, ge=1, le=18, description="Filter by book number"),
    chapter: Optional[int] = Query(None, ge=1, description="Filter by chapter number"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Results per page")
):
    """
    Search for verses containing specific text
    Supports full-text search in Devanagari
    """
    offset = (page - 1) * page_size
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Build query with optional filters
        where_clauses = ["text ILIKE %s"]
        params = [f"%{q}%"]
        
        if book:
            where_clauses.append("book_number = %s")
            params.append(book)
        
        if chapter:
            where_clauses.append("chapter_number = %s")
            params.append(chapter)
        
        where_sql = " AND ".join(where_clauses)
        
        # Get total count
        cursor.execute(f"""
            SELECT COUNT(*)
            FROM verses
            WHERE {where_sql}
        """, params)
        total_count = cursor.fetchone()['count']
        
        # Get paginated results
        params.extend([page_size, offset])
        cursor.execute(f"""
            SELECT id, line_id, book_number, chapter_number, verse_number, pada,
                   text, is_prose, is_header, has_semicolon, metre_type
            FROM verses
            WHERE {where_sql}
            ORDER BY book_number, chapter_number, verse_number, pada
            LIMIT %s OFFSET %s
        """, params)
        
        verses = cursor.fetchall()
        
        return {
            "verses": verses,
            "total_count": total_count,
            "page": page,
            "page_size": page_size
        }


# Range query endpoint
@app.get("/api/verses/range", response_model=List[VerseModel])
async def get_verse_range(
    start: str = Query(..., description="Start line ID (e.g., '06023001a')"),
    end: str = Query(..., description="End line ID (e.g., '06023018d')")
):
    """Get a range of verses by line ID"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, line_id, book_number, chapter_number, verse_number, pada,
                   text, is_prose, is_header, has_semicolon, metre_type
            FROM verses
            WHERE line_id >= %s AND line_id <= %s
            ORDER BY line_id
        """, (start, end))
        
        verses = cursor.fetchall()
        
        if not verses:
            raise HTTPException(
                status_code=404,
                detail=f"No verses found in range {start} to {end}"
            )
        
        return verses


# Speakers endpoint
@app.get("/api/speakers", response_model=List[SpeakerModel])
async def get_speakers(
    book: Optional[int] = Query(None, ge=1, le=18),
    chapter: Optional[int] = Query(None, ge=1)
):
    """Get speaker attributions (headers like 'जनमेजय उवाच')"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        query = """
            SELECT id, line_id, book_number, chapter_number, verse_number, speaker_name
            FROM speakers
        """
        params = []
        
        where_clauses = []
        if book:
            where_clauses.append("book_number = %s")
            params.append(book)
        
        if chapter:
            where_clauses.append("chapter_number = %s")
            params.append(chapter)
        
        if where_clauses:
            query += " WHERE " + " AND ".join(where_clauses)
        
        query += " ORDER BY book_number, chapter_number, verse_number"
        
        cursor.execute(query, params)
        speakers = cursor.fetchall()
        
        return speakers


# Statistics endpoint
@app.get("/api/stats")
async def get_statistics():
    """Get database statistics"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Total verses
        cursor.execute("SELECT COUNT(*) as total FROM verses")
        total_verses = cursor.fetchone()['total']
        
        # Total books
        cursor.execute("SELECT COUNT(*) as total FROM books")
        total_books = cursor.fetchone()['total']
        
        # Total chapters
        cursor.execute("SELECT COUNT(*) as total FROM chapters")
        total_chapters = cursor.fetchone()['total']
        
        # Verses by book
        cursor.execute("""
            SELECT b.book_number, b.book_name_transliterated, COUNT(v.id) as verse_count
            FROM books b
            LEFT JOIN verses v ON b.book_number = v.book_number
            GROUP BY b.book_number, b.book_name_transliterated
            ORDER BY b.book_number
        """)
        verses_by_book = cursor.fetchall()
        
        return {
            "total_verses": total_verses,
            "total_books": total_books,
            "total_chapters": total_chapters,
            "verses_by_book": verses_by_book
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
