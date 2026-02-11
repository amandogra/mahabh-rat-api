# Mahabharata API

A comprehensive REST API for querying the Mahabharata in Devanagari script, based on the text from [bombay.indology.info](https://bombay.indology.info/mahabharata/welcome.html).

## Features

- ✅ Full Mahabharata text in Devanagari (all 18 Parvas)
- ✅ Search verses by book, chapter, verse number
- ✅ Full-text search in Devanagari
- ✅ Speaker attribution tracking
- ✅ Complete verse assembly (combining padas)
- ✅ Metre type identification (Anushtubh, Trishtubh)
- ✅ RESTful API with comprehensive documentation
- ✅ Docker support for easy deployment

## Database Schema

The database consists of 4 main tables:

1. **books** - The 18 main Parvas
2. **chapters** - Adhyayas within each Parva
3. **verses** - Individual verse lines (padas)
4. **speakers** - Speaker attributions (e.g., "जनमेजय उवाच")

## Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone or download the project files
cd mahabharata-api

# Start the database and API
docker-compose up -d

# Wait for database to initialize (about 30 seconds)
# Then load the Mahabharata text
docker-compose exec api python parser.py load

# Check the API
curl http://localhost:8000/api/books
```

The API will be available at: http://localhost:8000

Interactive documentation: http://localhost:8000/docs

### Option 2: Manual Installation

#### Prerequisites

- Python 3.9+
- PostgreSQL 12+

#### Setup

1. **Create PostgreSQL database:**

```bash
createdb mahabharata
psql mahabharata < schema.sql
```

2. **Install Python dependencies:**

```bash
pip install -r requirements.txt
```

3. **Configure database connection:**

Copy `.env.example` to `.env` and update with your database credentials:

```bash
cp .env.example .env
# Edit .env with your database details
```

Or update the `DB_CONFIG` directly in `parser.py` and `api.py`.

4. **Load the Mahabharata text:**

```bash
# This will download all 18 books and load them into the database
python parser.py load

# Or if you already have the text files:
python parser.py load /path/to/text/files
```

5. **Start the API server:**

```bash
uvicorn api:app --reload
```

The API will be available at: http://localhost:8000

## API Endpoints

### Books (Parvas)

```bash
# Get all books
GET /api/books

# Get specific book
GET /api/books/{book_number}
```

### Chapters (Adhyayas)

```bash
# Get all chapters in a book
GET /api/books/{book_number}/chapters

# Get specific chapter
GET /api/books/{book_number}/chapters/{chapter_number}
```

### Verses

```bash
# Get all verses in a chapter
GET /api/books/{book_number}/chapters/{chapter_number}/verses

# Get all verses in a chapter as complete verses (padas combined)
GET /api/books/{book_number}/chapters/{chapter_number}/verses?complete=true

# Get specific verse
GET /api/books/{book_number}/chapters/{chapter_number}/verses/{verse_number}

# Get verse by line ID
GET /api/verses/{line_id}

# Get verse range
GET /api/verses/range?start=06023001a&end=06023018d
```

### Search

```bash
# Search for verses containing text
GET /api/search?q=धर्म

# Search with filters
GET /api/search?q=धर्म&book=6&chapter=23

# Paginated search
GET /api/search?q=धर्म&page=2&page_size=20
```

### Other Endpoints

```bash
# Get speaker attributions
GET /api/speakers?book=1&chapter=1

# Get statistics
GET /api/stats

# Health check
GET /health
```

## Example Usage

### Python

```python
import requests

# Get the Bhagavad Gita (Book 6, Chapter 23)
response = requests.get('http://localhost:8000/api/books/6/chapters/23/verses')
verses = response.json()

for verse in verses:
    print(f"{verse['line_id']}: {verse['text']}")
```

### JavaScript

```javascript
// Search for verses containing "धर्म"
fetch('http://localhost:8000/api/search?q=धर्म')
  .then(response => response.json())
  .then(data => {
    console.log(`Found ${data.total_count} verses`);
    data.verses.forEach(verse => {
      console.log(`${verse.line_id}: ${verse.text}`);
    });
  });
```

### cURL

```bash
# Get first verse of the Gita
curl http://localhost:8000/api/verses/06023001a

# Search for "कुरुक्षेत्र"
curl "http://localhost:8000/api/search?q=कुरुक्षेत्र"
```

## Line ID Format

Each verse line has a unique 9-character ID:

```
06023001a
│││││││└─ Pada (a, b, c, d for verses; A, B for prose; space for headers)
││││││└── Verse number (3 digits)
│││││└─── Chapter number (3 digits)
││└────── Book number (2 digits)
```

Examples:
- `06023001a` - Book 6, Chapter 23, Verse 1, Pada a (first pada of Bhagavad Gita)
- `01003001A` - Book 1, Chapter 3, Verse 1, Prose line

## Text Format Details

The text follows the format from bombay.indology.info:

1. **Regular verses (Anushtubh)**: Two padas per line (a+b or c+d)
2. **Longer metres (Trishtubh)**: Padas separated by semicolon
3. **Prose passages**: Indicated by capital letter pada
4. **Speaker headers**: Indicated by space in pada position

## Database Statistics

After loading, you can view statistics:

```bash
python parser.py stats
```

Expected output:
```
MAHABHARATA DATABASE STATISTICS
======================================================================
Total verses in database: ~200,000

Verses by Book:
----------------------------------------------------------------------
Book  Name                           Verses
----------------------------------------------------------------------
1     Adi Parva                      ~15,000
2     Sabha Parva                    ~5,500
...
```

## API Documentation

Interactive API documentation is available at:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Architecture

```
┌─────────────────┐
│   Client App    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   FastAPI App   │ (api.py)
│   Port 8000     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  PostgreSQL DB  │ (schema.sql)
│   Port 5432     │
└─────────────────┘
         ▲
         │
┌────────┴────────┐
│  Parser Script  │ (parser.py)
│  Loads data     │
└─────────────────┘
```

## Project Structure

```
mahabharata-api/
├── api.py                 # FastAPI application
├── parser.py              # Text parser and loader
├── schema.sql             # Database schema
├── requirements.txt       # Python dependencies
├── Dockerfile             # Docker image
├── docker-compose.yml     # Docker orchestration
├── .env.example           # Environment variables template
├── README.md              # This file
└── data/                  # Downloaded text files (created automatically)
```

## Advanced Usage

### Custom Queries

You can write custom SQL queries against the database:

```python
import psycopg2

conn = psycopg2.connect(
    host="localhost",
    database="mahabharata",
    user="postgres",
    password="your_password"
)

cursor = conn.cursor()

# Get all verses with the word "धर्म"
cursor.execute("""
    SELECT book_number, chapter_number, verse_number, text
    FROM verses
    WHERE text LIKE '%धर्म%'
    ORDER BY book_number, chapter_number, verse_number
""")

for row in cursor.fetchall():
    print(row)
```

### Adding Translations

You can extend the schema to add translations:

```sql
CREATE TABLE translations (
    id SERIAL PRIMARY KEY,
    line_id VARCHAR(9) REFERENCES verses(line_id),
    language VARCHAR(10), -- 'en', 'hi', etc.
    translation TEXT,
    translator VARCHAR(100)
);
```

### Adding Commentary

```sql
CREATE TABLE commentaries (
    id SERIAL PRIMARY KEY,
    line_id VARCHAR(9) REFERENCES verses(line_id),
    commentator VARCHAR(100),
    commentary TEXT,
    source VARCHAR(200)
);
```

## Performance

- **Database**: ~200,000 verses loaded in ~2-3 minutes
- **Search**: Full-text search with GIN index, <100ms for most queries
- **API Response**: Typical response time <50ms

## Troubleshooting

### Database Connection Error

```bash
# Check if PostgreSQL is running
systemctl status postgresql

# Check connection
psql -U postgres -d mahabharata -c "SELECT COUNT(*) FROM verses;"
```

### Docker Issues

```bash
# View logs
docker-compose logs api
docker-compose logs db

# Restart services
docker-compose restart

# Rebuild
docker-compose down
docker-compose up --build
```

### Text Loading Issues

```bash
# Check if files are downloading
ls -lh data/

# Test parser manually
python parser.py load
```

## Contributing

Contributions welcome! Areas for improvement:

- Add translations (English, Hindi, etc.)
- Add commentaries (Shankara, Ramanuja, etc.)
- Improve search with fuzzy matching
- Add GraphQL endpoint
- Create frontend application
- Add more metadata (characters, events, etc.)

## License

This project is released under the MIT License. The Mahabharata text is from bombay.indology.info and is in the public domain.

## Acknowledgments

- Text source: [Bombay Edition of the Mahabharata](https://bombay.indology.info/mahabharata/welcome.html)
- Critical Edition prepared by the Bhandarkar Oriental Research Institute, Pune

## Contact

For issues, questions, or suggestions, please open an issue on GitHub.

---

**Note**: The first time you run the parser, it will download all 18 books of the Mahabharata (total ~50MB). This may take a few minutes depending on your internet connection.
