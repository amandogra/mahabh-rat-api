# Mahabharata API - Quick Start Guide

## 🚀 Fast Setup with Docker (Recommended)

```bash
# 1. Start the services
docker-compose up -d

# 2. Wait 30 seconds for database initialization

# 3. Load the Mahabharata text
docker-compose exec api python parser.py load

# 4. Test the API
curl http://localhost:8000/api/books

# 5. Open interactive documentation
open http://localhost:8000/docs
```

That's it! ✅

## 🔧 Manual Setup (Alternative)

### Prerequisites
- Python 3.9+
- PostgreSQL 12+

### Steps

```bash
# 1. Run the setup script
chmod +x setup.sh
./setup.sh

# 2. Activate virtual environment
source venv/bin/activate

# 3. Start the API
uvicorn api:app --reload

# 4. In another terminal, test it
python examples.py
```

## 📚 Common Operations

### Get the Bhagavad Gita

```bash
# All verses
curl http://localhost:8000/api/books/6/chapters/23/verses

# Complete verses (padas combined)
curl http://localhost:8000/api/books/6/chapters/23/verses?complete=true

# First verse only
curl http://localhost:8000/api/verses/06023001a
```

### Search for Text

```bash
# Search for "धर्म"
curl "http://localhost:8000/api/search?q=धर्म"

# Search in Book 6 only
curl "http://localhost:8000/api/search?q=धर्म&book=6"

# Search with pagination
curl "http://localhost:8000/api/search?q=कर्म&page=1&page_size=10"
```

### Get Statistics

```bash
# API statistics
curl http://localhost:8000/api/stats

# Database statistics (command line)
python parser.py stats
```

## 📖 Example Python Client

```python
import requests

# Get all books
books = requests.get('http://localhost:8000/api/books').json()
for book in books:
    print(f"{book['book_number']}. {book['book_name_transliterated']}")

# Get Bhagavad Gita verses
verses = requests.get(
    'http://localhost:8000/api/books/6/chapters/23/verses',
    params={'complete': True}
).json()

for verse in verses[:5]:  # First 5 verses
    print(f"Verse {verse['verse_number']}: {verse['full_verse']}")

# Search
results = requests.get(
    'http://localhost:8000/api/search',
    params={'q': 'धर्म', 'book': 6}
).json()

print(f"Found {results['total_count']} verses")
```

## 🐛 Troubleshooting

### Database Connection Error
```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Check connection
psql -U postgres -d mahabharata -c "SELECT COUNT(*) FROM verses;"
```

### Docker Issues
```bash
# View logs
docker-compose logs api
docker-compose logs db

# Restart
docker-compose restart

# Complete rebuild
docker-compose down
docker-compose up --build
```

### API Not Loading Data
```bash
# Check if data is loaded
curl http://localhost:8000/api/stats

# If total_verses is 0, load data:
python parser.py load

# Or with Docker:
docker-compose exec api python parser.py load
```

## 📚 Next Steps

1. **Explore API Documentation**: http://localhost:8000/docs
2. **Run Examples**: `python examples.py`
3. **Read Full README**: See README.md for detailed documentation
4. **Run Tests**: `pytest test_api.py -v`

## 🔗 Key Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/books` | List all 18 books |
| `GET /api/books/{book}/chapters` | List chapters in a book |
| `GET /api/books/{book}/chapters/{chapter}/verses` | Get verses |
| `GET /api/verses/{line_id}` | Get verse by ID |
| `GET /api/search?q={text}` | Search verses |
| `GET /api/stats` | Database statistics |
| `GET /docs` | Interactive API docs |

## 💡 Tips

- **Line IDs**: Format is `BBCCCVVVP` (Book, Chapter, Verse, Pada)
  - Example: `06023001a` = Book 6, Chapter 23, Verse 1, Pada a
  
- **Pagination**: Use `page` and `page_size` parameters for large results

- **Complete Verses**: Add `?complete=true` to get both padas combined

- **Filtering**: Most endpoints support filtering by book, chapter, etc.

## 📞 Getting Help

- **Documentation**: See README.md
- **API Docs**: http://localhost:8000/docs
- **Examples**: Run `python examples.py`
- **Tests**: Run `pytest test_api.py -v`

---

**Ready to start exploring the Mahabharata!** 🙏
