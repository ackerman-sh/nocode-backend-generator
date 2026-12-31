import React from 'react';
import { Link } from 'react-router-dom';
import { Code, Shield, Zap } from 'lucide-react';

export default function Landing() {
  return (
    <div className="min-h-screen bg-gray-900 text-white flex flex-col">
      <nav className="p-6 flex justify-between items-center border-b border-gray-800">
        <div className="flex items-center space-x-2">
          <Shield className="text-blue-500 w-8 h-8" />
          <span className="text-2xl font-bold tracking-wider">No-Code Backend Engine</span>
        </div>
        <Link to="/auth" className="px-6 py-2 bg-blue-600 hover:bg-blue-500 rounded font-semibold transition">
          Login / Register
        </Link>
      </nav>

      <main className="flex-grow flex flex-col items-center justify-center text-center px-4">
        <h1 className="text-5xl md:text-7xl font-extrabold mb-6 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-emerald-400">
          Visual Meta-Development
        </h1>
        <p className="text-xl text-gray-400 max-w-2xl mb-10">
          Design production-grade, highly secure backend architectures visually. We handle the scaffolding, security middleware, and code generation automatically.
        </p>
        
        <div className="grid md:grid-cols-3 gap-8 max-w-5xl mt-8">
          <div className="bg-gray-800 p-6 rounded-xl border border-gray-700 text-left">
            <Code className="text-blue-400 mb-4 w-10 h-10" />
            <h3 className="text-xl font-bold mb-2">Visual Canvas</h3>
            <p className="text-gray-400 text-sm">Drag and drop Flask and FastAPI modules to build your architecture without writing boilerplate.</p>
          </div>
          <div className="bg-gray-800 p-6 rounded-xl border border-gray-700 text-left">
            <Shield className="text-emerald-400 mb-4 w-10 h-10" />
            <h3 className="text-xl font-bold mb-2">Secure by Default</h3>
            <p className="text-gray-400 text-sm">Automated CSRF protection, secure session management, and JWT integration baked into the generated code.</p>
          </div>
          <div className="bg-gray-800 p-6 rounded-xl border border-gray-700 text-left">
            <Zap className="text-amber-400 mb-4 w-10 h-10" />
            <h3 className="text-xl font-bold mb-2">Instant Generation</h3>
            <p className="text-gray-400 text-sm">Compile your visual graph directly into a deployable physical workspace on your server in milliseconds.</p>
          </div>
        </div>
      </main>
    </div>
  );
}
