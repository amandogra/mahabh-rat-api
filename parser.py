#!/usr/bin/env python3
"""
Mahabharata Text Parser and Database Loader
Parses the Devanagari text from bombay.indology.info format and loads into PostgreSQL
"""

import re
import sys
import os
from typing import Optional, Tuple, Dict
import psycopg2
from psycopg2.extras import execute_values
import requests
from pathlib import Path


class MahabharataParser:
    """Parser for Mahabharata text in the bombay.indology.info format"""
    
    # Line format: 9 characters - BBCCCVVVP
    # BB = Book (2 digits)
    # CCC = Chapter (3 digits)
    # VVV = Verse (3 digits)
    # P = Pada (1 character: a-d for verses, A-D for prose, space for headers)
    
    LINE_PATTERN = re.compile(r'^(\d{2})(\d{3})(\d{3})([a-dA-D\s])\s+(.+)$')
    
    def __init__(self, db_config: Dict[str, str]):
        """
        Initialize parser with database configuration
        
        Args:
            db_config: Dictionary with keys 'host', 'database', 'user', 'password'
        """
        self.db_config = db_config
        self.conn = None
        self.cursor = None
        
    def connect_db(self):
        """Establish database connection"""
        try:
            self.conn = psycopg2.connect(**self.db_config)
            self.cursor = self.conn.cursor()
            print("✓ Connected to database")
        except Exception as e:
            print(f"✗ Database connection failed: {e}")
            sys.exit(1)
    
    def close_db(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
    
    def parse_line(self, line: str) -> Optional[Tuple]:
        """
        Parse a single line of Mahabharata text
        
        Args:
            line: Raw text line
            
        Returns:
            Tuple of (line_id, book, chapter, verse, pada, text, is_prose, is_header, has_semicolon)
            or None if line doesn't match format
        """
        line = line.strip()
        if not line:
            return None
        
        match = self.LINE_PATTERN.match(line)
        if not match:
            return None
        
        book = int(match.group(1))
        chapter = int(match.group(2))
        verse = int(match.group(3))
        pada = match.group(4)
        text = match.group(5).strip()
        
        # Determine line type
        is_prose = pada.isupper()  # Capital letter indicates prose
        is_header = pada == ' '     # Space indicates speaker header
        has_semicolon = ';' in text  # Semicolon indicates longer metre
        
        # Create line ID
        line_id = f"{book:02d}{chapter:03d}{verse:03d}{pada}"
        
        return (line_id, book, chapter, verse, pada, text, is_prose, is_header, has_semicolon)
    
    def insert_verse(self, verse_data: Tuple):
        """Insert a single verse into the database"""
        line_id, book, chapter, verse, pada, text, is_prose, is_header, has_semicolon = verse_data
        
        # Determine metre type
        metre_type = None
        if has_semicolon:
            metre_type = 'trishtubh'
        elif not is_prose and not is_header:
            metre_type = 'anushtubh'
        
        # Insert or update chapter
        self.cursor.execute("""
            INSERT INTO chapters (book_number, chapter_number)
            VALUES (%s, %s)
            ON CONFLICT (book_number, chapter_number) DO NOTHING
        """, (book, chapter))
        
        # Insert verse
        self.cursor.execute("""
            INSERT INTO verses (
                line_id, book_number, chapter_number, verse_number, pada,
                text, is_prose, is_header, has_semicolon, metre_type
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (line_id) DO UPDATE SET
                text = EXCLUDED.text,
                is_prose = EXCLUDED.is_prose,
                is_header = EXCLUDED.is_header,
                has_semicolon = EXCLUDED.has_semicolon,
                metre_type = EXCLUDED.metre_type
        """, (line_id, book, chapter, verse, pada, text, is_prose, is_header, has_semicolon, metre_type))
        
        # If it's a header, extract speaker name
        if is_header and 'उवाच' in text:
            speaker_name = text.strip()
            self.cursor.execute("""
                INSERT INTO speakers (line_id, book_number, chapter_number, verse_number, speaker_name)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (line_id) DO UPDATE SET
                    speaker_name = EXCLUDED.speaker_name
            """, (line_id, book, chapter, verse, speaker_name))
    
    def parse_file(self, filepath: str, book_number: int) -> int:
        """
        Parse a single book file
        
        Args:
            filepath: Path to text file
            book_number: Book number (1-18)
            
        Returns:
            Number of verses parsed
        """
        count = 0
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    verse_data = self.parse_line(line)
                    if verse_data:
                        try:
                            self.insert_verse(verse_data)
                            count += 1
                            if count % 1000 == 0:
                                self.conn.commit()
                                print(f"  Processed {count} lines from Book {book_number}...")
                        except Exception as e:
                            print(f"  ✗ Error on line {line_num}: {e}")
                            continue
                
                self.conn.commit()
                print(f"✓ Book {book_number}: Loaded {count} verses")
                
        except FileNotFoundError:
            print(f"✗ File not found: {filepath}")
        except Exception as e:
            print(f"✗ Error parsing file {filepath}: {e}")
            self.conn.rollback()
        
        return count
    
    def download_file(self, book_number: int, output_dir: str = 'data') -> Optional[str]:
        """
        Download a book file from bombay.indology.info
        
        Args:
            book_number: Book number (1-18)
            output_dir: Directory to save downloaded files
            
        Returns:
            Path to downloaded file or None if failed
        """
        # URL pattern for the Devanagari text files
        url = f"https://bombay.indology.info/mahabharata/text/UD/MBh{book_number:02d}.txt"
        
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        filepath = os.path.join(output_dir, f"mbh{book_number:02d}_dn.txt")
        
        try:
            print(f"Downloading Book {book_number} from {url}...")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            print(f"✓ Downloaded Book {book_number}")
            return filepath
            
        except Exception as e:
            print(f"✗ Failed to download Book {book_number}: {e}")
            return None
    
    def load_all_books(self, data_dir: str = 'data', download: bool = True):
        """
        Load all 18 books of the Mahabharata
        
        Args:
            data_dir: Directory containing or to download text files
            download: Whether to download files if not present
        """
        self.connect_db()
        
        total_verses = 0
        
        for book_num in range(1, 19):  # 18 books
            filepath = os.path.join(data_dir, f"mbh{book_num:02d}_dn.txt")
            
            # Download if file doesn't exist and download is enabled
            if not os.path.exists(filepath) and download:
                filepath = self.download_file(book_num, data_dir)
                if not filepath:
                    continue
            elif not os.path.exists(filepath):
                print(f"✗ File not found: {filepath} (use download=True to download)")
                continue
            
            count = self.parse_file(filepath, book_num)
            total_verses += count
        
        print(f"\n{'='*60}")
        print(f"✓ Total verses loaded: {total_verses}")
        print(f"{'='*60}")
        
        self.close_db()
    
    def get_stats(self):
        """Print database statistics"""
        self.connect_db()
        
        # Total verses
        self.cursor.execute("SELECT COUNT(*) FROM verses")
        total_verses = self.cursor.fetchone()[0]
        
        # Verses by book
        self.cursor.execute("""
            SELECT b.book_number, b.book_name_transliterated, COUNT(v.id) as verse_count
            FROM books b
            LEFT JOIN verses v ON b.book_number = v.book_number
            GROUP BY b.book_number, b.book_name_transliterated
            ORDER BY b.book_number
        """)
        
        print("\n" + "="*70)
        print("MAHABHARATA DATABASE STATISTICS")
        print("="*70)
        print(f"\nTotal verses in database: {total_verses}")
        print("\nVerses by Book:")
        print("-"*70)
        print(f"{'Book':<5} {'Name':<30} {'Verses':<10}")
        print("-"*70)
        
        for book_num, book_name, count in self.cursor.fetchall():
            print(f"{book_num:<5} {book_name:<30} {count:<10}")
        
        print("-"*70)
        
        self.close_db()


def main():
    """Main function to run the parser"""
    
    # Database configuration
    # MODIFY THESE SETTINGS FOR YOUR DATABASE
    db_config = {
        'host': 'localhost',
        'database': 'mahabharata',
        'user': 'postgres',
        'password': 'your_password_here',
        'port': 5432
    }
    
    # You can also use environment variables
    # db_config = {
    #     'host': os.getenv('DB_HOST', 'localhost'),
    #     'database': os.getenv('DB_NAME', 'mahabharata'),
    #     'user': os.getenv('DB_USER', 'postgres'),
    #     'password': os.getenv('DB_PASSWORD', ''),
    #     'port': os.getenv('DB_PORT', 5432)
    # }
    
    parser = MahabharataParser(db_config)
    
    # Command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == 'stats':
            parser.get_stats()
        elif command == 'load':
            data_dir = sys.argv[2] if len(sys.argv) > 2 else 'data'
            parser.load_all_books(data_dir=data_dir, download=True)
        else:
            print("Usage:")
            print("  python parser.py load [data_dir]  - Load all books (downloads if needed)")
            print("  python parser.py stats            - Show database statistics")
    else:
        # Default: load all books
        parser.load_all_books(download=True)


if __name__ == '__main__':
    main()
