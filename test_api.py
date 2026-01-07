"""Test script to call the FinChat API and save the response."""
import httpx
import json

def test_api():
    print("Sending request to FinChat API...")
    r = httpx.post(
        'http://127.0.0.1:8000/api/v1/chat',
        json={'query': 'THYAO analizi'},
        timeout=600.0
    )
    
    data = r.json()
    
    # Save full response to file
    with open('api_response.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*60)
    print("FINCHAT API TEST RESULTS")
    print("="*60)
    
    print(f"\nSymbol: {data.get('symbol')}")
    print(f"\nProcessing Info:")
    info = data.get('processing_info', {})
    print(f"  - Macro Data: {info.get('has_macro_data')}")
    print(f"  - Technical Data: {info.get('has_technical_data')}")
    print(f"  - Fundamental Data: {info.get('has_fundamental_data')}")
    
    print(f"\n--- MACRO ANALYSIS ({len(data.get('macro_analysis', ''))} chars) ---")
    print(data.get('macro_analysis', '')[:500] + "..." if len(data.get('macro_analysis', '')) > 500 else data.get('macro_analysis', ''))
    
    print(f"\n--- TECHNICAL ANALYSIS ({len(data.get('technical_analysis', ''))} chars) ---")
    print(data.get('technical_analysis', '')[:500] + "..." if len(data.get('technical_analysis', '')) > 500 else data.get('technical_analysis', ''))
    
    print(f"\n--- FUNDAMENTAL ANALYSIS ({len(data.get('fundamental_analysis', ''))} chars) ---")
    print(data.get('fundamental_analysis', '')[:500] + "..." if len(data.get('fundamental_analysis', '')) > 500 else data.get('fundamental_analysis', ''))
    
    print(f"\n--- SYNTHESIS ({len(data.get('synthesis', ''))} chars) ---")
    print(data.get('synthesis', '')[:1000] + "..." if len(data.get('synthesis', '')) > 1000 else data.get('synthesis', ''))
    
    print("\n" + "="*60)
    print("Full response saved to: api_response.json")
    print("="*60)

if __name__ == "__main__":
    test_api()
