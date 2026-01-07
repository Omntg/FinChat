"use client";

import { useState, FormEvent } from "react";
import { Input } from "@/components/ui/input";
import { Search, TrendingUp } from "lucide-react";

interface SearchHeroProps {
    onSearch: (ticker: string) => void;
    isLoading: boolean;
}

export function SearchHero({ onSearch, isLoading }: SearchHeroProps) {
    const [ticker, setTicker] = useState("");

    const handleSubmit = (e: FormEvent) => {
        e.preventDefault();
        if (ticker.trim() && !isLoading) {
            onSearch(ticker.trim().toUpperCase());
        }
    };

    return (
        <div className="relative py-12 md:py-20">
            {/* Background gradient effect */}
            <div className="absolute inset-0 overflow-hidden">
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-primary/5 rounded-full blur-3xl" />
            </div>

            <div className="relative z-10 flex flex-col items-center text-center max-w-3xl mx-auto px-4">
                {/* Logo/Brand */}
                <div className="flex items-center gap-3 mb-6">
                    <div className="p-3 bg-card rounded-xl border border-border">
                        <TrendingUp className="w-8 h-8 text-primary" strokeWidth={1.5} />
                    </div>
                    <h1 className="text-3xl md:text-4xl font-semibold text-foreground tracking-tight">
                        FinChat
                    </h1>
                </div>

                {/* Tagline */}
                <p className="text-muted-foreground text-lg mb-8 max-w-lg">
                    Yapay zeka destekli finansal analiz platformu. Hisse senedi kodunu girin,
                    kapsamlı bir analiz raporu alın.
                </p>

                {/* Search Input */}
                <form onSubmit={handleSubmit} className="w-full max-w-xl">
                    <div className="relative">
                        <Search
                            className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-muted-foreground"
                            strokeWidth={1.5}
                        />
                        <Input
                            type="text"
                            placeholder="Hisse senedi kodu girin (örn: THYAO)..."
                            value={ticker}
                            onChange={(e) => setTicker(e.target.value)}
                            disabled={isLoading}
                            className="w-full h-14 pl-12 pr-4 text-lg bg-card border-border focus:border-primary focus:ring-1 focus:ring-primary placeholder:text-muted-foreground/60"
                        />
                        <button
                            type="submit"
                            disabled={!ticker.trim() || isLoading}
                            className="absolute right-2 top-1/2 -translate-y-1/2 px-6 py-2 bg-primary text-primary-foreground rounded-lg font-medium hover:bg-primary/90 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                            Analiz Et
                        </button>
                    </div>
                </form>

                {/* Hint text */}
                <p className="text-muted-foreground/60 text-sm mt-4">
                    BIST hisse senetleri için analiz yapabilirsiniz
                </p>
            </div>
        </div>
    );
}
