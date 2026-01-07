import os
import sys
import subprocess
import time
from datetime import datetime

def run_step(step_name, command):
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] >>> Starting Step: {step_name}")
    print(f"Command: {command}")
    
    start_time = time.time()
    try:
        # Run command and capture output
        result = subprocess.run(
            command, 
            shell=True, 
            check=True, 
            text=True, 
            capture_output=True,
            encoding='utf-8' # Ensure UTF-8 for Turkish chars
        )
        duration = time.time() - start_time
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ✔ Step '{step_name}' Completed ({duration:.2f}s)")
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        duration = time.time() - start_time
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ✘ Step '{step_name}' FAILED ({duration:.2f}s)")
        print("Error Output:")
        print(e.stderr)
        return False, e.stderr

def main():
    print("="*60)
    print(" MACRO WAVES ORCHESTRATOR - SYSTEM START")
    print("="*60)
    
    # 1. Environment Check
    if not os.getenv("EVDS_API_KEY"):
        print("CRITICAL ERROR: EVDS_API_KEY not found in environment variables.")
        sys.exit(1)
        
    log_content = []
    
    # 2. Fetch External Data (CDS)
    success, output = run_step("Fetch CDS Data", "python fetch_and_parse_cds.py")
    log_content.append("--- CDS FETCH OUTPUT ---" + output)
    if not success:
        print("Warning: CDS Fetch failed. Pipeline will try to use old data.")
    
    # 3. Run Main Pipeline
    success, output = run_step("Run Macro Pipeline", "python macro_waves_pipeline.py")
    log_content.append("--- PIPELINE OUTPUT ---" + output)
    
    if success:
        print("\n\n>>> SYSTEM EXECUTION SUCCESSFUL <<<")
        # Print the final report part from the pipeline output
        if "MACRO WAVES REPORT" in output:
            report_part = output.split("MACRO WAVES REPORT")[1]
            print("\nMACRO WAVES REPORT" + report_part)
    else:
        print("\n>>> SYSTEM EXECUTION FAILED <<<")

    # 4. Save Logs
    with open("system_run.log", "w", encoding="utf-8") as f:
        f.write("\n".join(log_content))
    print(f"\nFull logs saved to 'system_run.log'")

if __name__ == "__main__":
    main()
