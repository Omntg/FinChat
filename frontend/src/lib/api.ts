export interface AnalysisResponse {
    symbol: string | null;
    macro_analysis: string | null;
    technical_analysis: string | null;
    fundamental_analysis: string | null;
    synthesis: string;
    processing_info: {
        has_macro_data: boolean;
        has_technical_data: boolean;
        has_fundamental_data: boolean;
    };
}

export interface ApiError {
    detail: string;
}

const API_BASE_URL = "http://127.0.0.1:8000";

export async function analyzeStock(ticker: string): Promise<AnalysisResponse> {
    const response = await fetch(`${API_BASE_URL}/api/v1/chat`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ query: ticker }),
    });

    if (!response.ok) {
        const error: ApiError = await response.json();
        throw new Error(error.detail || "Analysis failed");
    }

    return response.json();
}
