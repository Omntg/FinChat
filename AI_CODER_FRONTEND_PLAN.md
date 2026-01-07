# PROJECT SPECIFICATION: FinChat Modern Frontend (Next.js + Shadcn/UI)

## 1. Project Goal
Build a premium, modern, "dark-themed" web interface for the FinChat financial analysis engine.
The design must be institutional, trustworthy, and visually striking (NO neon/gamer aesthetics).

## 2. Tech Stack
*   **Framework:** Next.js 14+ (App Router, TypeScript).
*   **Styling:** Tailwind CSS.
*   **UI Library:** Shadcn/UI (This is CRITICAL for the premium look).
*   **Icons:** Lucide React.
*   **State Management:** React Hooks / Context API.
*   **Markdown:** `react-markdown` (to render LLM outputs nicely).

## 3. Visual Design Language
*   **Theme:** Deep Dark Mode.
    *   Background: `#0A0B10` (Rich dark, not pure black).
    *   Cards: Slightly lighter dark (`#121212`) with subtle 1px borders (`#2A2A2A`).
    *   Text: High opacity white (`#E0E0E0`) for body, muted gray (`#9E9E9E`) for secondary.
*   **Accents:** Minimal use of "Electric Blue" or "Emerald Green" only for active states/buttons.
*   **Typography:** `Inter` for UI, `Roboto Mono` for numbers/financial data.
*   **Vibe:** Professional, Clean, High-Tech, "Bloomberg Terminal met Apple Design".

### CRITICAL VISUAL STANDARDS (Elite Quality)
*   **NO Emojis:** Do NOT use standard colorful emojis (e.g., 🚀, 📈) in the UI. They look cheap.
*   **Iconography:** Use **Lucide React** exclusively.
    *   Style: Thin strokes (1.5px), consistent size, monochrome colors (white or muted gray).
    *   Example: Use a clean `TrendingUp` icon instead of a chart emoji.
*   **Illustrations:** If visual assets are needed for empty states, use **Abstract Geometric Shapes** or subtle data-viz patterns. NO cartoonish human illustrations.
*   **Quality:** Every pixel must scream "Institutional Finance Tool".

## 4. Layout & User Experience

### A. The "Dashboard" Layout
1.  **Header:** Minimal logo (left), User Profile (right).
2.  **Hero/Search (Top Center):** 
    *   A large, commanding Search Input using Shadcn Input.
    *   Placeholder: "Hisse senedi kodu girin (örn: THYAO)..."

### B. The Analysis Grid (The Core Request)
When analysis loads, display a structured grid:
*   **Row 1 (The 3 Pillars):** Three equal-width columns side-by-side.
    *   **Col 1:** 🌍 **Makro Dalga Analizi**
    *   **Col 2:** 📈 **Teknik Analiz**
    *   **Col 3:** 🏢 **Temel Analiz**
*   **Row 2 (The Synthesis):** One full-width container below Row 1.
    *   **Content:** 🧠 **Yapay Zeka Sentezi & Karar Raporu**

### C. The "Hype" Loading State (CRITICAL)
Since the backend takes time, we must keep the user engaged.
*   Do NOT show a simple spinner.
*   **Feature:** Implement a "Dynamic Typing Status" component in the center of the screen while loading.
*   **Behavior:** Cycle through exciting, professional messages every 3 seconds:
    *   "Küresel piyasa sinyalleri taranıyor..."
    *   "Bilanço derinliklerine iniliyor..."
    *   "Trend algoritmaları çalıştırılıyor..."
    *   "Risk matrisleri hesaplanıyor..."
    *   "Yapay zeka kararını veriyor..."
*   **Visual:** Use a typing effect or smooth fade transition for these texts.

## 5. Implementation Steps for AI Coder

1.  **Setup:**
    *   Initialize `frontend/` using `npx create-next-app@latest`.
    *   Configure Tailwind and Shadcn/UI (init command).
2.  **Components:**
    *   Create `AnalysisCard` component (with title, content area).
    *   Create `SearchHero` component.
    *   Create `TypingLoader` component (The hype loader).
3.  **API Integration:**
    *   Create a service to call `http://127.0.0.1:8000/api/v1/chat`.
    *   Handle the JSON response. Map `macro_analysis`, `technical_analysis`, `fundamental_analysis` to the 3 columns.
    *   Map `synthesis` to the bottom full-width section.
4.  **Markdown Rendering:**
    *   The backend returns Markdown text. Use `react-markdown` with `tailwindcss-typography` (prose) plugin to render headers, lists, and bold text beautifully within the cards.

## 6. Constraints
*   Do NOT use standard HTML elements without styling. Always use Shadcn/Tailwind classes.
*   Ensure the layout is responsive (stack columns on mobile).
