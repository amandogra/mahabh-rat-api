-- Mahabharata Database Schema
-- PostgreSQL 12+

-- Drop existing tables if they exist
DROP TABLE IF EXISTS speakers CASCADE;
DROP TABLE IF EXISTS verses CASCADE;
DROP TABLE IF EXISTS chapters CASCADE;
DROP TABLE IF EXISTS books CASCADE;

-- Books table (Parvas)
CREATE TABLE books (
    book_number INTEGER PRIMARY KEY,
    book_name_devanagari VARCHAR(100),
    book_name_transliterated VARCHAR(100),
    book_name_english VARCHAR(100),
    total_chapters INTEGER DEFAULT 0,
    total_verses INTEGER DEFAULT 0,
    description TEXT
);

-- Chapters table (Adhyayas)
CREATE TABLE chapters (
    id SERIAL PRIMARY KEY,
    book_number INTEGER NOT NULL,
    chapter_number INTEGER NOT NULL,
    chapter_name_devanagari VARCHAR(200),
    chapter_name_transliterated VARCHAR(200),
    total_verses INTEGER DEFAULT 0,
    UNIQUE(book_number, chapter_number),
    FOREIGN KEY (book_number) REFERENCES books(book_number) ON DELETE CASCADE
);

-- Verses table (main content)
CREATE TABLE verses (
    id SERIAL PRIMARY KEY,
    line_id VARCHAR(9) UNIQUE NOT NULL,
    book_number INTEGER NOT NULL,
    chapter_number INTEGER NOT NULL,
    verse_number INTEGER NOT NULL,
    pada CHAR(1) NOT NULL, -- 'a', 'b', 'c', 'd' for verses; 'A', 'B', etc. for prose; ' ' for headers
    text TEXT NOT NULL,
    is_prose BOOLEAN DEFAULT FALSE,
    is_header BOOLEAN DEFAULT FALSE,
    has_semicolon BOOLEAN DEFAULT FALSE, -- indicates longer metre like trishtubh
    metre_type VARCHAR(50), -- e.g., 'trishtubh', 'anushtubh', etc.
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (book_number) REFERENCES books(book_number) ON DELETE CASCADE
);

-- Speakers table (for headers like "जनमेजय उवाच")
CREATE TABLE speakers (
    id SERIAL PRIMARY KEY,
    line_id VARCHAR(9) UNIQUE NOT NULL,
    book_number INTEGER NOT NULL,
    chapter_number INTEGER NOT NULL,
    verse_number INTEGER NOT NULL,
    speaker_name VARCHAR(100) NOT NULL,
    FOREIGN KEY (book_number) REFERENCES books(book_number) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX idx_verses_book ON verses(book_number);
CREATE INDEX idx_verses_chapter ON verses(book_number, chapter_number);
CREATE INDEX idx_verses_verse ON verses(book_number, chapter_number, verse_number);
CREATE INDEX idx_verses_pada ON verses(pada);
CREATE INDEX idx_verses_line_id ON verses(line_id);

-- Full-text search index (for Sanskrit text)
CREATE INDEX idx_verses_text_search ON verses USING gin(to_tsvector('simple', text));

-- Indexes for speakers
CREATE INDEX idx_speakers_book_chapter ON speakers(book_number, chapter_number);

-- Indexes for chapters
CREATE INDEX idx_chapters_book ON chapters(book_number);

-- Insert the 18 books (Parvas) of Mahabharata
INSERT INTO books (book_number, book_name_devanagari, book_name_transliterated, book_name_english) VALUES
(1, 'आदिपर्व', 'Adi Parva', 'The Book of the Beginning'),
(2, 'सभापर्व', 'Sabha Parva', 'The Book of the Assembly Hall'),
(3, 'वनपर्व', 'Vana Parva', 'The Book of the Forest'),
(4, 'विराटपर्व', 'Virata Parva', 'The Book of Virata'),
(5, 'उद्योगपर्व', 'Udyoga Parva', 'The Book of the Effort'),
(6, 'भीष्मपर्व', 'Bhishma Parva', 'The Book of Bhishma'),
(7, 'द्रोणपर्व', 'Drona Parva', 'The Book of Drona'),
(8, 'कर्णपर्व', 'Karna Parva', 'The Book of Karna'),
(9, 'शल्यपर्व', 'Shalya Parva', 'The Book of Shalya'),
(10, 'सौप्तिकपर्व', 'Sauptika Parva', 'The Book of the Sleeping Warriors'),
(11, 'स्त्रीपर्व', 'Stri Parva', 'The Book of the Women'),
(12, 'शान्तिपर्व', 'Shanti Parva', 'The Book of Peace'),
(13, 'अनुशासनपर्व', 'Anushasana Parva', 'The Book of the Instructions'),
(14, 'अश्वमेधिकपर्व', 'Ashvamedhika Parva', 'The Book of the Horse Sacrifice'),
(15, 'आश्रमवासिकपर्व', 'Ashramavasika Parva', 'The Book of the Hermitage'),
(16, 'मौसलपर्व', 'Mausala Parva', 'The Book of the Clubs'),
(17, 'महाप्रस्थानिकपर्व', 'Mahaprasthanika Parva', 'The Book of the Great Journey'),
(18, 'स्वर्गारोहणपर्व', 'Svargarohana Parva', 'The Book of the Ascent to Heaven');

-- Create a view for complete verses (combining both padas)
CREATE VIEW complete_verses AS
SELECT 
    v1.book_number,
    v1.chapter_number,
    v1.verse_number,
    v1.text || ' ' || COALESCE(v2.text, '') AS full_verse,
    v1.is_prose,
    v1.metre_type
FROM verses v1
LEFT JOIN verses v2 ON 
    v1.book_number = v2.book_number 
    AND v1.chapter_number = v2.chapter_number 
    AND v1.verse_number = v2.verse_number 
    AND v1.pada = 'a' 
    AND v2.pada = 'b'
WHERE v1.pada = 'a' AND v1.is_header = false;

-- Function to get verse count for a chapter
CREATE OR REPLACE FUNCTION update_chapter_verse_count()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE chapters
    SET total_verses = (
        SELECT COUNT(DISTINCT verse_number)
        FROM verses
        WHERE book_number = NEW.book_number
        AND chapter_number = NEW.chapter_number
    )
    WHERE book_number = NEW.book_number
    AND chapter_number = NEW.chapter_number;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to automatically update verse counts
CREATE TRIGGER trigger_update_chapter_verse_count
AFTER INSERT OR UPDATE OR DELETE ON verses
FOR EACH ROW
EXECUTE FUNCTION update_chapter_verse_count();

-- Function to update book statistics
CREATE OR REPLACE FUNCTION update_book_stats()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE books
    SET 
        total_chapters = (SELECT COUNT(DISTINCT chapter_number) FROM chapters WHERE book_number = NEW.book_number),
        total_verses = (SELECT COUNT(DISTINCT verse_number) FROM verses WHERE book_number = NEW.book_number)
    WHERE book_number = NEW.book_number;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update book statistics
CREATE TRIGGER trigger_update_book_stats
AFTER INSERT OR UPDATE OR DELETE ON chapters
FOR EACH ROW
EXECUTE FUNCTION update_book_stats();

COMMENT ON TABLE books IS 'The 18 main books (Parvas) of the Mahabharata';
COMMENT ON TABLE chapters IS 'Chapters (Adhyayas) within each book';
COMMENT ON TABLE verses IS 'Individual verse lines with their pada (quarter-verse) designation';
COMMENT ON TABLE speakers IS 'Speaker attributions for dialogue headers';
