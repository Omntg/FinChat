"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Loader2 } from "lucide-react";

const loadingMessages = [
  "Küresel piyasa sinyalleri taranıyor...",
  "Bilanço derinliklerine iniliyor...",
  "Trend algoritmaları çalıştırılıyor...",
  "Risk matrisleri hesaplanıyor...",
  "Yapay zeka kararını veriyor...",
];

export function TypingLoader() {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [displayedText, setDisplayedText] = useState("");
  const [isTyping, setIsTyping] = useState(true);

  useEffect(() => {
    const currentMessage = loadingMessages[currentIndex];
    
    if (isTyping) {
      if (displayedText.length < currentMessage.length) {
        const timeout = setTimeout(() => {
          setDisplayedText(currentMessage.slice(0, displayedText.length + 1));
        }, 40);
        return () => clearTimeout(timeout);
      } else {
        // Finished typing, wait then move to next
        const timeout = setTimeout(() => {
          setIsTyping(false);
        }, 2000);
        return () => clearTimeout(timeout);
      }
    } else {
      // Move to next message
      const timeout = setTimeout(() => {
        setCurrentIndex((prev) => (prev + 1) % loadingMessages.length);
        setDisplayedText("");
        setIsTyping(true);
      }, 300);
      return () => clearTimeout(timeout);
    }
  }, [displayedText, isTyping, currentIndex]);

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] space-y-8">
      {/* Animated loader icon */}
      <div className="relative">
        <div className="absolute inset-0 bg-primary/20 rounded-full blur-xl animate-pulse" />
        <div className="relative p-6 bg-card rounded-full border border-border">
          <Loader2 className="w-10 h-10 text-primary animate-spin" strokeWidth={1.5} />
        </div>
      </div>

      {/* Typing text */}
      <div className="text-center max-w-md">
        <AnimatePresence mode="wait">
          <motion.div
            key={currentIndex}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.3 }}
            className="h-8"
          >
            <span className="text-lg text-muted-foreground">
              {displayedText}
              <span className="cursor-blink text-primary">|</span>
            </span>
          </motion.div>
        </AnimatePresence>
      </div>

      {/* Progress dots */}
      <div className="flex gap-2">
        {loadingMessages.map((_, index) => (
          <div
            key={index}
            className={`w-2 h-2 rounded-full transition-colors duration-300 ${
              index === currentIndex
                ? "bg-primary"
                : index < currentIndex
                ? "bg-primary/50"
                : "bg-border"
            }`}
          />
        ))}
      </div>
    </div>
  );
}
