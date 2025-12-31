'use client';

import { useState } from 'react';

interface Question {
  category: string;
  question: string;
  reference: string;
  priority: string;
}

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [status, setStatus] = useState('');
  const [uploadedFilename, setUploadedFilename] = useState('');

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setStatus('');
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setStatus('Please select a PDF file');
      return;
    }

    setUploading(true);
    setStatus('Uploading file...');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('http://127.0.0.1:8000/upload', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) throw new Error('Upload failed');

      const data = await response.json();
      setUploadedFilename(data.filename);
      setStatus('File uploaded successfully! Click "Analyze" to process.');
    } catch (err) {
      console.error(err);
      setStatus('Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  const handleAnalyze = async () => {
    if (!uploadedFilename) {
      setStatus('Please upload a file first');
      return;
    }

    setAnalyzing(true);
    setStatus('Analyzing RFP document... This may take a few minutes.');

    try {
      const response = await fetch(`http://127.0.0.1:8000/analyze?filename=${uploadedFilename}`, {
        method: 'POST',
      });

      if (!response.ok) throw new Error('Analysis failed');

      const data = await response.json();
      setStatus(`Analysis complete! Generated ${data.questions_generated} questions.`);

      // Fetch the markdown file to parse questions
      const mdResponse = await fetch('http://127.0.0.1:8000/download/markdown');
      const mdText = await mdResponse.text();

      // Parse markdown to extract questions (simple parsing)
      const parsedQuestions = parseMarkdown(mdText);
      setQuestions(parsedQuestions);
    } catch (err) {
      console.error(err);
      setStatus('Analysis failed. Please try again.');
    } finally {
      setAnalyzing(false);
    }
  };

  const parseMarkdown = (md: string): Question[] => {
    const questions: Question[] = [];
    const sections = md.split('## ').slice(1);

    sections.forEach((section) => {
      const lines = section.trim().split('\n');
      const category = lines[0].trim();

      let question = '';
      let reference = '';
      let priority = '';

      lines.forEach((line) => {
        if (line.includes('**Question:**')) {
          question = line.replace('- **Question:**', '').trim();
        } else if (line.includes('**Reference:**')) {
          reference = line.replace('- **Reference:**', '').trim();
        } else if (line.includes('**Priority:**')) {
          priority = line.replace('- **Priority:**', '').trim();
        }
      });

      if (question) {
        questions.push({ category, question, reference, priority });
      }
    });

    return questions;
  };

  const downloadFile = async (format: 'markdown' | 'excel') => {
    try {
      const response = await fetch(`http://127.0.0.1:8000/download/${format}`);
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = format === 'markdown' ? 'clarifications.md' : 'clarifications.xlsx';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Download failed:', err);
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority.toLowerCase()) {
      case 'high':
        return 'bg-red-500/20 text-red-300 border-red-500/50';
      case 'medium':
        return 'bg-amber-500/20 text-amber-300 border-amber-500/50';
      case 'low':
        return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/50';
      default:
        return 'bg-slate-500/20 text-slate-300 border-slate-500/50';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900">
      {/* Hero Section */}
      <div className="relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-r from-indigo-500/10 to-purple-500/10 backdrop-blur-3xl" />

        <div className="relative max-w-7xl mx-auto px-6 py-16">
          <div className="text-center space-y-6">
            <h1 className="text-6xl font-bold bg-gradient-to-r from-indigo-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
              AI RFP Analyst
            </h1>
            <p className="text-xl text-slate-300 max-w-2xl mx-auto">
              Transform your RFP documents into actionable pre-bid clarification questions using advanced AI analysis
            </p>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="max-w-7xl mx-auto px-6 pb-16">
        {/* Upload Section */}
        <div className="glass-card p-8 mb-8">
          <h2 className="text-2xl font-semibold text-white mb-6">Upload RFP Document</h2>

          <div className="space-y-6">
            <div className="upload-zone">
              <input
                type="file"
                accept=".pdf"
                onChange={handleFileChange}
                className="hidden"
                id="file-upload"
              />
              <label
                htmlFor="file-upload"
                className="flex flex-col items-center justify-center cursor-pointer"
              >
                <svg className="w-16 h-16 text-indigo-400 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                </svg>
                <p className="text-lg text-slate-300 mb-2">
                  {file ? file.name : 'Click to select PDF file'}
                </p>
                <p className="text-sm text-slate-500">or drag and drop</p>
              </label>
            </div>

            <div className="flex gap-4">
              <button
                onClick={handleUpload}
                disabled={!file || uploading}
                className="btn-primary flex-1"
              >
                {uploading ? 'Uploading...' : 'Upload File'}
              </button>

              <button
                onClick={handleAnalyze}
                disabled={!uploadedFilename || analyzing}
                className="btn-secondary flex-1"
              >
                {analyzing ? 'Analyzing...' : 'Analyze RFP'}
              </button>
            </div>

            {status && (
              <div className="status-message">
                <p className="text-slate-200">{status}</p>
              </div>
            )}
          </div>
        </div>

        {/* Results Section */}
        {questions.length > 0 && (
          <div className="glass-card p-8">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-2xl font-semibold text-white">
                Clarification Questions ({questions.length})
              </h2>

              <div className="flex gap-3">
                <button
                  onClick={() => downloadFile('markdown')}
                  className="btn-download"
                >
                  Download MD
                </button>
                <button
                  onClick={() => downloadFile('excel')}
                  className="btn-download"
                >
                  Download Excel
                </button>
              </div>
            </div>

            <div className="space-y-4">
              {questions.map((q, idx) => (
                <div key={idx} className="question-card">
                  <div className="flex items-start justify-between mb-3">
                    <span className="category-badge">{q.category}</span>
                    <span className={`priority-badge ${getPriorityColor(q.priority)}`}>
                      {q.priority}
                    </span>
                  </div>

                  <p className="text-lg text-white mb-2 font-medium">{q.question}</p>
                  <p className="text-sm text-slate-400 italic">{q.reference}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
