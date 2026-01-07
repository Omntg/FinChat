import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import ReactMarkdown from "react-markdown";
import { LucideIcon } from "lucide-react";

interface AnalysisCardProps {
    title: string;
    icon: LucideIcon;
    content: string;
    accentColor?: "blue" | "emerald" | "purple" | "amber";
}

const accentColors = {
    blue: "text-blue-400",
    emerald: "text-emerald-400",
    purple: "text-purple-400",
    amber: "text-amber-400",
};

const accentBorders = {
    blue: "border-t-blue-500",
    emerald: "border-t-emerald-500",
    purple: "border-t-purple-500",
    amber: "border-t-amber-500",
};

export function AnalysisCard({
    title,
    icon: Icon,
    content,
    accentColor = "blue",
}: AnalysisCardProps) {
    return (
        <Card className={`bg-card border-border border-t-2 ${accentBorders[accentColor]} h-full flex flex-col`}>
            <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-3 text-foreground">
                    <div className={`p-2 rounded-lg bg-secondary ${accentColors[accentColor]}`}>
                        <Icon className="w-5 h-5" strokeWidth={1.5} />
                    </div>
                    <span className="text-lg font-semibold">{title}</span>
                </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 overflow-y-auto max-h-[500px]">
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
                        {content}
                    </ReactMarkdown>
                </div>
            </CardContent>
        </Card>
    );
}
