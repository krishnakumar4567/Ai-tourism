# AICTE MIC Travel & Tourism Innovation App

A software project for the AICTE / MIC Student Innovation Department theme: **Travel & Tourism**.

The app helps users choose a destination and then gives a complete travel solution:

- User signup/login and profile preferences
- Budget, location, and interest based travel input
- AI-style recommendations for places, hotels, and restaurants
- Day-wise trip planner with route and time schedule
- Hotel and local service booking flow
- Nearby restaurant information
- 24/7 chatbot support using Grok API when configured
- Safety contacts, safe area tips, and travel alerts
- GPS-ready nearby place suggestions
- MongoDB database storage

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- Database: MongoDB
- AI Assistant: Grok-compatible API integration

## Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Start MongoDB locally, or set a MongoDB Atlas URI:

```bash
$env:MONGO_URI="mongodb://localhost:27017/"
```

3. Optional: configure Grok chatbot:

```bash
$env:GROK_API_KEY="your_api_key"
```

4. Run the app:

```bash
python app.py
```

5. Open:

```text
http://127.0.0.1:5000
```

## Notes

If `GROK_API_KEY` is not set, the chatbot still works with a local fallback assistant so the demo can run offline.
