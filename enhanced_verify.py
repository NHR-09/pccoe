import requests, time, json, os
from pathlib import Path

def enhanced_verify():
    try:
        data = {
            "repo_url": "https://github.com/octocat/Hello-World.git",
            "branch": "master"
        }
        
        print("Submitting job...")
        r = requests.post('http://127.0.0.1:5000/api/analyze', json=data)
        job_id = r.json()['job_id']
        print(f"Job started: {job_id}")
        
        job_dir = Path(f"output/{job_id}")
        print(f"Expected job directory: {job_dir.absolute()}")
        
        for i in range(20):
            if job_dir.exists():
                print(f"✓ Job directory found at iteration {i}")
                break
            time.sleep(1)
        else:
            print("✗ Job directory never appeared!")
        
        print("Waiting for completion...")
        for i in range(60):
            res = requests.get(f"http://127.0.0.1:5000/api/jobs/{job_id}/status")
            status = res.json()
            if status.get('status') == 'completed':
                print("Job reported COMPLETED")
                break
            elif status.get('status') == 'failed':
                print(f"Job reported FAILED: {status.get('error')}")
                break
            time.sleep(2)
        
        output_file = job_dir / "final_result.json"
        if output_file.exists():
            print(f"✓ Output file found: {output_file}")
            with open(output_file, 'r') as f:
                result = json.load(f)
            print("Keys in result:", list(result.keys()))
        else:
            print(f"✗ Output file NOT found at {output_file}")
            # List current output directory
            print("Contents of output/ directory:")
            print(os.listdir("output"))
            if job_dir.exists():
                print(f"Contents of {job_dir}:")
                print(os.listdir(job_dir))

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    enhanced_verify()
