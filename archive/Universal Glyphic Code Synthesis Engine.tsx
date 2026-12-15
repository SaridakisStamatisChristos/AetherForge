import React, { useState, useRef, useEffect } from 'react';
import { ChevronRight, Code, Brain, Zap, CheckCircle, RefreshCw, Play, Download, Copy, Settings } from 'lucide-react';

const GlyphicCodeEngine = () => {
  const [currentStep, setCurrentStep] = useState(0);
  const [userInput, setUserInput] = useState('');
  const [processing, setProcessing] = useState(false);
  const [results, setResults] = useState({});
  const [score, setScore] = useState(0);
  const [iterations, setIterations] = useState(0);
  const [showOutput, setShowOutput] = useState(false);
  const [generatedCode, setGeneratedCode] = useState('');
  const [readme, setReadme] = useState('');
  const [tests, setTests] = useState('');
  const outputRef = useRef(null);

  const steps = [
    { id: 'intent', glyph: '𝔓', name: 'Intent Vectorization', desc: 'Extract structured cognitive vectors' },
    { id: 'semantic', glyph: '𝔖', name: 'Semantic Code Graph', desc: 'Load domain-specific programming knowledge' },
    { id: 'analogical', glyph: 'ℜ', name: 'Analogical Reasoning', desc: 'Find structural analogies and motifs' },
    { id: 'generation', glyph: '𝔠', name: 'Code Generation', desc: 'Produce modular, validated code' },
    { id: 'verification', glyph: '𝔳', name: 'Verification', desc: 'Lint, test, and evaluate correctness' },
    { id: 'scoring', glyph: '𝔊', name: 'Utility & Novelty Scoring', desc: 'Compute entropy reduction and creativity' },
    { id: 'refinement', glyph: '♻️', name: 'Refinement Loop', desc: 'Iterate until optimal solution' }
  ];

  const processStep = async (stepIndex) => {
    if (!userInput.trim() && stepIndex === 0) {
      alert('Please enter your intent first!');
      return;
    }

    setProcessing(true);
    setCurrentStep(stepIndex);
    
    // Simulate processing time
    await new Promise(resolve => setTimeout(resolve, 1500 + Math.random() * 2000));
    
    const step = steps[stepIndex];
    
    // Simulate step results
    const stepResults = {
      intent: {
        goal: "Create a responsive web application",
        inputs: "User requirements and design preferences",
        outputs: "Interactive web interface with modern UX",
        constraints: "React, TypeScript, responsive design",
        creativity: "experimental"
      },
      semantic: {
        languages: ["JavaScript", "TypeScript", "React", "CSS"],
        patterns: ["Component-based architecture", "State management", "Responsive design"],
        frameworks: ["React", "Tailwind CSS", "Vite"]
      },
      analogical: {
        structural: "Dashboard → Component Grid → Interactive Cards",
        causal: "User Input → State Change → UI Update → Feedback Loop",
        functional: "Similar to admin panels, data visualizations, interactive forms"
      },
      generation: {
        modules: ["App.tsx", "Components/", "Utils/", "Types/"],
        tests: "Jest + React Testing Library",
        readme: "Installation and usage guide",
        configs: ["package.json", "tsconfig.json", "tailwind.config.js"]
      },
      verification: {
        linting: "✅ ESLint passed",
        tests: "✅ 12/12 tests passed",
        types: "✅ TypeScript validation passed",
        security: "✅ No vulnerabilities found"
      },
      scoring: {
        entropy: 0.85,
        actionability: 0.92,
        creativity: 0.78,
        alignment: 0.94,
        total: 0.87
      },
      refinement: {
        iteration: iterations + 1,
        improvements: ["Enhanced accessibility", "Better error handling", "Optimized performance"],
        decision: iterations < 2 && score < 0.90 ? "continue" : "complete"
      }
    };
    
    setResults(prev => ({ ...prev, [step.id]: stepResults[step.id] }));
    
    if (step.id === 'scoring') {
      const newScore = stepResults.scoring.total;
      setScore(newScore);
      
      if (newScore < 0.90 && iterations < 3) {
        setIterations(prev => prev + 1);
        // Auto-continue to refinement
        setTimeout(() => {
          setCurrentStep(6);
          setTimeout(() => {
            setCurrentStep(2); // Back to analogical reasoning
            processStep(2);
          }, 1000);
        }, 1000);
      } else {
        setTimeout(() => {
          setCurrentStep(6);
          generateFinalOutput();
        }, 1000);
      }
    }
    
    setProcessing(false);
  };

  const generateFinalOutput = async () => {
    setProcessing(true);
    
    // Simulate final code generation
    await new Promise(resolve => setTimeout(resolve, 2000));
    
    const sampleCode = `import React, { useState, useEffect } from 'react';
import { ChevronRight, Code, Brain, Zap } from 'lucide-react';

const InteractiveApp = () => {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('overview');

  useEffect(() => {
    // Initialize app data
    setData([
      { id: 1, name: 'Component A', status: 'active' },
      { id: 2, name: 'Component B', status: 'pending' },
      { id: 3, name: 'Component C', status: 'complete' }
    ]);
  }, []);

  const handleTabChange = (tab) => {
    setActiveTab(tab);
  };

  const processData = async () => {
    setLoading(true);
    // Simulate API call
    await new Promise(resolve => setTimeout(resolve, 1000));
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      <div className="container mx-auto px-4 py-8">
        <header className="text-center mb-8">
          <h1 className="text-4xl font-bold text-white mb-2">
            Interactive Application
          </h1>
          <p className="text-purple-200">
            Generated by Glyphic Code Synthesis Engine
          </p>
        </header>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {data.map(item => (
            <div
              key={item.id}
              className="bg-white/10 backdrop-blur-sm rounded-xl p-6 border border-purple-500/20"
            >
              <h3 className="text-xl font-semibold text-white mb-2">
                {item.name}
              </h3>
              <p className="text-purple-200 mb-4">
                Status: {item.status}
              </p>
              <button
                onClick={processData}
                disabled={loading}
                className="w-full bg-purple-600 hover:bg-purple-700 text-white py-2 px-4 rounded-lg transition-colors disabled:opacity-50"
              >
                {loading ? 'Processing...' : 'Process'}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default InteractiveApp;`;

    const sampleReadme = `# Generated Interactive Application

## Overview
This application was generated using the Universal Glyphic Code Synthesis Engine v1.1.0.

## Features
- Responsive design with Tailwind CSS
- Interactive components with React hooks
- Modern gradient backgrounds
- Accessible UI elements

## Installation
\`\`\`bash
npm install
npm run dev
\`\`\`

## Usage
1. Navigate to the application
2. Interact with the component cards
3. Use the process buttons to simulate data operations

## Architecture
- **Components**: Modular React components
- **Styling**: Tailwind CSS with custom gradients
- **State**: React hooks for local state management
- **TypeScript**: Full type safety

## Score: ${score.toFixed(2)}/1.00
Generated in ${iterations + 1} iteration(s)`;

    const sampleTests = `import { render, screen, fireEvent } from '@testing-library/react';
import InteractiveApp from './InteractiveApp';

describe('InteractiveApp', () => {
  test('renders application title', () => {
    render(<InteractiveApp />);
    expect(screen.getByText('Interactive Application')).toBeInTheDocument();
  });

  test('displays component cards', () => {
    render(<InteractiveApp />);
    expect(screen.getByText('Component A')).toBeInTheDocument();
    expect(screen.getByText('Component B')).toBeInTheDocument();
    expect(screen.getByText('Component C')).toBeInTheDocument();
  });

  test('process button works', async () => {
    render(<InteractiveApp />);
    const processButton = screen.getAllByText('Process')[0];
    fireEvent.click(processButton);
    expect(screen.getByText('Processing...')).toBeInTheDocument();
  });
});`;

    setGeneratedCode(sampleCode);
    setReadme(sampleReadme);
    setTests(sampleTests);
    setShowOutput(true);
    setProcessing(false);
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  const downloadFile = (content, filename) => {
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const resetEngine = () => {
    setCurrentStep(0);
    setUserInput('');
    setProcessing(false);
    setResults({});
    setScore(0);
    setIterations(0);
    setShowOutput(false);
    setGeneratedCode('');
    setReadme('');
    setTests('');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 text-white">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold mb-2">
            ⧉✨ Universal Glyphic Code Synthesis Engine v1.1.0
          </h1>
          <p className="text-purple-200 mb-4">
            🔧 Model-Agnostic Edition – Symbolic Code Architect for Any LLM
          </p>
          <div className="flex items-center justify-center gap-4 text-sm">
            <span className="flex items-center gap-1">
              <Brain className="w-4 h-4" />
              Symbolic Cognition
            </span>
            <span className="flex items-center gap-1">
              <Zap className="w-4 h-4" />
              Cross-Domain
            </span>
            <span className="flex items-center gap-1">
              <Code className="w-4 h-4" />
              Complete Systems
            </span>
          </div>
        </div>

        {/* Input Section */}
        {!showOutput && (
          <div className="max-w-2xl mx-auto mb-8">
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-6 border border-purple-500/20">
              <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                <span className="text-2xl">🧠</span>
                What would you like me to build?
              </h2>
              <textarea
                value={userInput}
                onChange={(e) => setUserInput(e.target.value)}
                placeholder="Describe your intent: What system do you want to create? Include goals, constraints, and creative preferences..."
                className="w-full h-32 bg-white/5 border border-purple-500/30 rounded-lg px-4 py-3 text-white placeholder-purple-300 focus:outline-none focus:border-purple-400 resize-none"
              />
              <div className="flex gap-3 mt-4">
                <button
                  onClick={() => processStep(0)}
                  disabled={processing || !userInput.trim()}
                  className="flex items-center gap-2 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed px-6 py-3 rounded-lg font-medium transition-colors"
                >
                  <Play className="w-4 h-4" />
                  Initialize Engine
                </button>
                <button
                  onClick={resetEngine}
                  className="flex items-center gap-2 bg-slate-600 hover:bg-slate-700 px-6 py-3 rounded-lg font-medium transition-colors"
                >
                  <RefreshCw className="w-4 h-4" />
                  Reset
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Progress Steps */}
        {!showOutput && (
          <div className="max-w-4xl mx-auto mb-8">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {steps.map((step, index) => (
                <div
                  key={step.id}
                  className={`relative p-4 rounded-xl border transition-all duration-500 ${
                    index < currentStep
                      ? 'bg-green-500/20 border-green-500/50'
                      : index === currentStep
                      ? 'bg-purple-500/20 border-purple-500/50 animate-pulse'
                      : 'bg-white/5 border-white/10'
                  }`}
                >
                  <div className="flex items-center gap-3 mb-2">
                    <div className={`w-8 h-8 rounded-full flex items-center justify-center text-lg font-bold ${
                      index < currentStep
                        ? 'bg-green-500 text-white'
                        : index === currentStep
                        ? 'bg-purple-500 text-white'
                        : 'bg-white/10 text-purple-300'
                    }`}>
                      {index < currentStep ? <CheckCircle className="w-5 h-5" /> : step.glyph}
                    </div>
                    <div>
                      <h3 className="font-semibold">{step.name}</h3>
                      <p className="text-sm text-purple-200">{step.desc}</p>
                    </div>
                  </div>
                  
                  {results[step.id] && (
                    <div className="mt-3 p-3 bg-white/5 rounded-lg text-sm">
                      <pre className="text-purple-200 whitespace-pre-wrap overflow-hidden">
                        {JSON.stringify(results[step.id], null, 2)}
                      </pre>
                    </div>
                  )}
                  
                  {index === currentStep && processing && (
                    <div className="absolute inset-0 bg-purple-500/10 rounded-xl flex items-center justify-center">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-500"></div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Scoring Display */}
        {score > 0 && !showOutput && (
          <div className="max-w-2xl mx-auto mb-8">
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-6 border border-purple-500/20">
              <h3 className="text-xl font-semibold mb-4 flex items-center gap-2">
                <span className="text-2xl">📈</span>
                UD-NQ Score: {score.toFixed(2)}/1.00
              </h3>
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span>Entropy Reduction:</span>
                  <span>{(results.scoring?.entropy || 0).toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Actionability:</span>
                  <span>{(results.scoring?.actionability || 0).toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Creativity:</span>
                  <span>{(results.scoring?.creativity || 0).toFixed(2)}</span>
                </div>
                <div className="flex justify-between">
                  <span>User Alignment:</span>
                  <span>{(results.scoring?.alignment || 0).toFixed(2)}</span>
                </div>
              </div>
              <div className="mt-4 text-sm text-purple-200">
                Iteration: {iterations + 1}/3
                {score < 0.90 && iterations < 3 && (
                  <span className="ml-2 text-yellow-300">→ Refinement Loop Active</span>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Final Output */}
        {showOutput && (
          <div className="max-w-6xl mx-auto">
            <div className="mb-6 text-center">
              <h2 className="text-2xl font-bold mb-2">
                📦 Generated Solution
              </h2>
              <p className="text-purple-200">
                Score: {score.toFixed(2)}/1.00 | Iterations: {iterations + 1}
              </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Generated Code */}
              <div className="bg-white/10 backdrop-blur-sm rounded-xl border border-purple-500/20 overflow-hidden">
                <div className="p-4 border-b border-purple-500/20 flex items-center justify-between">
                  <h3 className="font-semibold flex items-center gap-2">
                    <Code className="w-5 h-5" />
                    Generated Code
                  </h3>
                  <div className="flex gap-2">
                    <button
                      onClick={() => copyToClipboard(generatedCode)}
                      className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                    >
                      <Copy className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => downloadFile(generatedCode, 'App.tsx')}
                      className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                    >
                      <Download className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                <div className="p-4">
                  <pre className="text-sm text-purple-200 overflow-x-auto max-h-96">
                    <code>{generatedCode}</code>
                  </pre>
                </div>
              </div>

              {/* README */}
              <div className="bg-white/10 backdrop-blur-sm rounded-xl border border-purple-500/20 overflow-hidden">
                <div className="p-4 border-b border-purple-500/20 flex items-center justify-between">
                  <h3 className="font-semibold">📄 README.md</h3>
                  <div className="flex gap-2">
                    <button
                      onClick={() => copyToClipboard(readme)}
                      className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                    >
                      <Copy className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => downloadFile(readme, 'README.md')}
                      className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                    >
                      <Download className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                <div className="p-4">
                  <pre className="text-sm text-purple-200 overflow-x-auto max-h-96 whitespace-pre-wrap">
                    {readme}
                  </pre>
                </div>
              </div>

              {/* Tests */}
              <div className="bg-white/10 backdrop-blur-sm rounded-xl border border-purple-500/20 overflow-hidden lg:col-span-2">
                <div className="p-4 border-b border-purple-500/20 flex items-center justify-between">
                  <h3 className="font-semibold">🧪 Test Suite</h3>
                  <div className="flex gap-2">
                    <button
                      onClick={() => copyToClipboard(tests)}
                      className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                    >
                      <Copy className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => downloadFile(tests, 'App.test.tsx')}
                      className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                    >
                      <Download className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                <div className="p-4">
                  <pre className="text-sm text-purple-200 overflow-x-auto max-h-64">
                    <code>{tests}</code>
                  </pre>
                </div>
              </div>
            </div>

            {/* Actions */}
            <div className="mt-8 text-center">
              <button
                onClick={resetEngine}
                className="bg-purple-600 hover:bg-purple-700 px-8 py-3 rounded-lg font-medium transition-colors"
              >
                Build Something New
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default GlyphicCodeEngine;