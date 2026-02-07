import requests, time, json, os
from pathlib import Path

def final_verify():
    try:
        data = {
            "repo_url": "https://github.com/octocat/Hello-World.git",
            "branch": "master"
        }
        
        print("Starting job...")
        r = requests.post('http://127.0.0.1:5000/api/analyze', json=data)
        job_id = r.json()['job_id']
        print(f"Job started: {job_id}")
        
        for i in range(60):
            res = requests.get(f"http://127.0.0.1:5000/api/jobs/{job_id}/status")
            status = res.json()
            if status.get('status') == 'completed':
                print("Job completed!")
                break
            time.sleep(2)
        
        output_file = Path(f"output/{job_id}/final_result.json")
        print(f"Checking output file: {output_file}")
        
        if output_file.exists():
            with open(output_file, 'r') as f:
                result = json.load(f)
            
            print("Keys found in result:", list(result.keys()))
            if "architecture" in result:
                print("✓ Success: 'architecture' found in result")
            else:
                print("✗ Failure: 'architecture' NOT found in result")
        else:
            print(f"✗ Failure: Output file {output_file} does not exist!")
            # Check if it was saved in output/ root
            root_output = Path("output/final_result.json")
            if root_output.exists():
                 print(f"Found root output: {root_output}")
                 with open(root_output, 'r') as f:
                    result = json.load(f)
                 print("Root result keys:", list(result.keys()))
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    final_verify()
