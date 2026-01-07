"use client";

import { useState } from "react";
import { Globe, BarChart3, Building2, Brain, AlertCircle } from "lucide-react";
import { SearchHero } from "@/components/search-hero";
import { TypingLoader } from "@/components/typing-loader";
import { AnalysisCard } from "@/components/analysis-card";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import ReactMarkdown from "react-markdown";
import { analyzeStock, AnalysisResponse } from "@/lib/api";

export default function Home() {
  const [isLoading, setIsLoading] = useState(false);
  const [analysisData, setAnalysisData] = useState<AnalysisResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [searchedTicker, setSearchedTicker] = useState<string>("");

  const handleSearch = async (ticker: string) => {
    setIsLoading(true);
    setError(null);
    setAnalysisData(null);
    setSearchedTicker(ticker);

    try {
      const data = await analyzeStock(ticker);
      setAnalysisData(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analiz sirasinda bir hata olustu");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-primary" strokeWidth={1.5} />
            <span className="font-semibold text-foreground">FinChat</span>
          </div>
          <div className="text-sm text-muted-foreground">
            Yapay Zeka Destekli Finansal Analiz
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Search Hero - Always visible */}
        <SearchHero onSearch={handleSearch} isLoading={isLoading} />

        {/* Loading State */}
        {isLoading && <TypingLoader />}

        {/* Error State */}
        {error && !isLoading && (
          <div className="flex flex-col items-center justify-center py-16">
            <div className="p-4 bg-destructive/10 rounded-xl border border-destructive/30 max-w-md text-center">
              <AlertCircle className="w-8 h-8 text-destructive mx-auto mb-3" strokeWidth={1.5} />
              <p className="text-foreground font-medium mb-1">Analiz Hatasi</p>
              <p className="text-muted-foreground text-sm">{error}</p>
            </div>
          </div>
        )}

        {/* Analysis Results */}
        {analysisData && !isLoading && (
          <div className="space-y-8 animate-in fade-in duration-500">
            {/* Result Header */}
            <div className="text-center">
              <h2 className="text-2xl font-semibold text-foreground mb-2">
                {searchedTicker} Analiz Raporu
              </h2>
              <p className="text-muted-foreground text-sm">
                {new Date(analysisData.timestamp).toLocaleString("tr-TR")}
              </p>
            </div>

            {/* Row 1: 3 Pillars - Equal Width Columns */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Column 1: Macro Analysis */}
              <AnalysisCard
                title="Makro Dalga Analizi"
                icon={Globe}
                content={analysisData.macro_analysis}
                accentColor="blue"
              />

              {/* Column 2: Technical Analysis */}
              <AnalysisCard
                title="Teknik Analiz"
                icon={BarChart3}
                content={analysisData.technical_analysis}
                accentColor="emerald"
              />

              {/* Column 3: Fundamental Analysis */}
              <AnalysisCard
                title="Temel Analiz"
                icon={Building2}
                content={analysisData.fundamental_analysis}
                accentColor="purple"
              />
            </div>

            {/* Row 2: Synthesis - Full Width */}
            <Card className="bg-card border-border border-t-2 border-t-amber-500">
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-3 text-foreground">
                  <div className="p-2 rounded-lg bg-secondary text-amber-400">
                    <Brain className="w-5 h-5" strokeWidth={1.5} />
                  </div>
                  <span className="text-lg font-semibold">
                    Yapay Zeka Sentezi ve Karar Raporu
                  </span>
                </CardTitle>
              </CardHeader>
              <CardContent className="max-h-[600px] overflow-y-auto">
                <div className="prose-finance">
                  <ReactMarkdown
                    components={{
                      h1: ({ children }) => (
                        <h1 className="text-xl font-semibold text-foreground mb-4">{children}</h1>
                      ),
                      h2: ({ children }) => (
                        <h2 className="text-lg font-semibold text-foreground mb-3">{children}</h2>
                      ),
                      h3: ({ children }) => (
                        <h3 className="text-base font-medium text-foreground mb-2">{children}</h3>
                      ),
                      p: ({ children }) => (
                        <p className="text-muted-foreground leading-relaxed mb-3">{children}</p>
                      ),
                      ul: ({ children }) => (
                        <ul className="text-muted-foreground mb-3 pl-5 list-disc space-y-1">{children}</ul>
                      ),
                      ol: ({ children }) => (
                        <ol className="text-muted-foreground mb-3 pl-5 list-decimal space-y-1">{children}</ol>
                      ),
                      li: ({ children }) => <li className="leading-relaxed">{children}</li>,
                      strong: ({ children }) => (
                        <strong className="text-foreground font-medium">{children}</strong>
                      ),
                      code: ({ children }) => (
                        <code className="bg-secondary px-1.5 py-0.5 rounded text-sm font-mono text-foreground">
                          {children}
                        </code>
                      ),
                      blockquote: ({ children }) => (
                        <blockquote className="border-l-2 border-primary pl-4 italic text-muted-foreground my-3">
                          {children}
                        </blockquote>
                      ),
                      hr: () => <hr className="border-border my-4" />,
                    }}
                  >
                    {analysisData.synthesis}
                  </ReactMarkdown>
                </div>
              </CardContent>
            </Card>

            {/* Disclaimer */}
            <div className="text-center text-muted-foreground/60 text-xs max-w-2xl mx-auto">
              Bu analiz raporları yapay zeka tarafından oluşturulmaktadır ve yatırım tavsiyesi niteliği taşımaz.
              Yatırım kararlarınızı vermeden önce profesyonel finansal danışmanlık almanızı öneririz.
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-border mt-16">
        <div className="max-w-7xl mx-auto px-4 py-8 text-center text-muted-foreground text-sm">
          FinChat - Yapay Zeka Destekli Finansal Analiz Platformu
        </div>
      </footer>
    </div>
  );
}
