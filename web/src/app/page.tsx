"use client";

import { motion } from "framer-motion";
import { Sparkles, MousePointer2, Zap, ArrowRight, Download, Layers, Share2 } from "lucide-react";
import Image from "next/image";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#0a0a0a] overflow-hidden relative">
      {/* Background Neon Orbs */}
      <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-[var(--neon-cyan)] opacity-10 blur-[120px] rounded-full" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-[var(--neon-violet)] opacity-10 blur-[120px] rounded-full" />

      {/* Nav */}
      <nav className="fixed top-0 w-full z-50 px-8 py-6 flex justify-between items-center backdrop-blur-md bg-black/50">
        <div className="flex items-center gap-3">
          <Image src="/logo.png" alt="Air Canvas Pro" width={40} height={40} className="rounded-lg shadow-[0_0_15px_rgba(0,243,255,0.4)]" />
          <span className="text-xl font-bold tracking-tighter text-white">AIR CANVAS <span className="text-[var(--neon-cyan)]">PRO</span></span>
        </div>
        <div className="hidden md:flex items-center gap-8 text-sm font-medium text-white/70">
          <a href="#features" className="hover:text-[var(--neon-cyan)] transition-colors">Features</a>
          <a href="#pricing" className="hover:text-[var(--neon-cyan)] transition-colors">Pricing</a>
          <button className="px-5 py-2 rounded-full border border-white/10 hover:border-[var(--neon-cyan)] transition-all">
            Login
          </button>
        </div>
      </nav>

      {/* Hero Section */}
      <main className="relative z-10 pt-32 pb-20 px-8 max-w-7xl mx-auto flex flex-col items-center text-center">
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/5 border border-white/10 mb-8"
        >
          <Sparkles className="w-4 h-4 text-[var(--neon-cyan)]" />
          <span className="text-sm font-medium text-white/80">Air Canvas Pro v2 is here</span>
        </motion.div>

        <motion.h1 
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.8, delay: 0.2 }}
          className="text-6xl md:text-8xl font-black tracking-tight mb-6 leading-[0.9]"
        >
          DRAW IN THE <br />
          <span className="text-gradient-neon">THIRD DIMENSION</span>
        </motion.h1>

        <motion.p 
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.8, delay: 0.4 }}
          className="text-lg md:text-xl text-white/50 max-w-2xl mb-12"
        >
          Transform your empty space into a vibrant canvas. Experience industry-leading
          hand tracking, hyper-neon aesthetics, and AI-powered shape snapping.
        </motion.p>

        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.6 }}
          className="flex flex-col sm:flex-row gap-4 mb-20"
        >
          <button className="px-8 py-4 bg-white text-black font-bold rounded-full hover:bg-[var(--neon-cyan)] hover:scale-105 transition-all flex items-center gap-2 group">
            Get Started Free <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </button>
          <button className="px-8 py-4 bg-white/5 border border-white/10 text-white font-bold rounded-full hover:bg-white/10 transition-all">
            View Case Studies
          </button>
        </motion.div>

        {/* Floating Mockup / UI */}
        <motion.div 
          initial={{ opacity: 0, y: 100 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 1, delay: 0.8 }}
          className="w-full max-w-5xl glass-card p-4 animate-float"
        >
          <div className="aspect-video bg-black/40 rounded-xl flex items-center justify-center relative overflow-hidden group">
            <div className="absolute inset-0 bg-gradient-to-tr from-[var(--neon-cyan)]/20 to-[var(--neon-violet)]/20 opacity-0 group-hover:opacity-100 transition-opacity duration-700" />
            <div className="relative z-10 flex flex-col items-center gap-4">
              <div className="w-16 h-16 rounded-full bg-white/10 flex items-center justify-center backdrop-blur-md">
                <MousePointer2 className="w-8 h-8 text-white rotate-12" />
              </div>
              <span className="text-white/40 text-sm font-medium">Interactive Demo Coming Soon</span>
            </div>
          </div>
        </motion.div>
      </main>

      {/* Features Grid */}
      <section id="features" className="py-20 px-8 max-w-7xl mx-auto">
        <div className="grid md:grid-cols-3 gap-8">
          {[
            { 
              icon: <Zap className="w-6 h-6 text-[var(--neon-cyan)]" />, 
              title: "Hyper-Neon Engine", 
              desc: "Dual-pass rendering for strokes that actually shimmer and glow." 
            },
            { 
              icon: <Layers className="w-6 h-6 text-[var(--neon-violet)]" />, 
              title: "Smart Snapping", 
              desc: "AI detects and corrects your geometric primitives in real-time." 
            },
            { 
              icon: <Download className="w-6 h-6 text-[var(--neon-pink)]" />, 
              title: "2X High-Res Export", 
              desc: "Upscaled PNG and SVG exports for professional creative workflows." 
            }
          ].map((feature, i) => (
            <div key={i} className="glass-card p-8 group hover:border-[var(--neon-cyan)]/50 transition-all">
              <div className="w-12 h-12 rounded-lg bg-white/5 flex items-center justify-center mb-6 group-hover:scale-110 transition-transform">
                {feature.icon}
              </div>
              <h3 className="text-xl font-bold mb-3">{feature.title}</h3>
              <p className="text-white/40 leading-relaxed">{feature.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 px-8 text-center max-w-7xl mx-auto border-t border-white/5">
        <h2 className="text-4xl md:text-5xl font-bold mb-8">Ready to evolve your workflow?</h2>
        <button className="px-10 py-5 bg-gradient-to-r from-[var(--neon-cyan)] to-[var(--neon-violet)] text-white font-black text-xl rounded-full hover:scale-105 transition-transform">
           JOIN THE PRO WAITLIST
        </button>
      </section>

      <footer className="py-12 px-8 text-center border-t border-white/5 opacity-40 text-sm">
        &copy; 2026 Air Canvas Pro. All rights reserved. Built for creators.
      </footer>
    </div>
  );
}
