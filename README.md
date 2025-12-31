# RFP Pre-Bid Clarification Generator

A premium AI-powered application that analyzes RFP documents and generates comprehensive pre-bid clarification questions.

## Features

- **File Upload**: Upload RFP PDF documents
- **AI Analysis**: Automated analysis using OpenRouter API
- **Question Generation**: Generate categorized clarification questions
- **Multiple Export Formats**: Download results as Markdown or Excel
- **Premium UI**: Modern glassmorphic design with smooth animations

## Tech Stack

### Backend
- **FastAPI**: High-performance Python web framework
- **OpenRouter API**: AI-powered RFP analysis
- **Python Libraries**: PyPDF2, openpyxl, requests

### Frontend
- **Next.js 16**: React framework with App Router
- **TypeScript**: Type-safe development
- **Tailwind CSS**: Utility-first styling
- **Glassmorphism**: Modern UI design

## Setup Instructions

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Make sure the `.env` file in the root directory contains your OpenRouter API key:
```
OPENROUTER_API_KEY=your_api_key_here
```

4. Start the FastAPI server:
```bash
uvicorn main:app --reload
```

The backend will run on `http://127.0.0.1:8000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will run on `http://localhost:3000`

## Usage

1. Open your browser and navigate to `http://localhost:3000`
2. Click the upload zone or drag and drop a PDF RFP document
3. Click "Upload File" to send the file to the server
4. Click "Analyze RFP" to start the AI analysis
5. View the generated clarification questions
6. Download results in Markdown or Excel format

## API Endpoints

- `GET /` - Health check
- `POST /upload` - Upload RFP PDF file
- `POST /analyze?filename={filename}` - Analyze uploaded RFP
- `GET /download/{format}` - Download results (format: markdown or excel)

## Project Structure

```
RFP_prebid/
├── backend/
│   ├── main.py              # FastAPI application
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── app/
│   │   ├── page.tsx        # Main page component
│   │   ├── layout.tsx      # Root layout
│   │   └── globals.css     # Global styles
│   └── package.json        # Node dependencies
├── uploads/                 # Uploaded PDF files
├── output/                  # Generated results
├── rfp_reader.py           # PDF reading logic
├── rfp_analyzer.py         # RFP analysis logic
├── clarification_generator.py  # Question generation
├── utils.py                # Utility functions
└── config.py               # Configuration
```

## License

MIT
