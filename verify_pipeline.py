import requests, time, json

def test_pipeline():
    try:
        with open('test_data.json', 'r') as f:
            data = json.load(f)
        
        r = requests.post('http://127.0.0.1:5000/api/analyze', json=data)
        if r.status_code != 200:
            print(f"Error starting job: {r.status_code} - {r.text}")
            return
            
        job_id = r.json()['job_id']
        print(f"Job started: {job_id}")
        
        for i in range(120): # Up to 10 minutes
            res = requests.get(f"http://127.0.0.1:5000/api/jobs/{job_id}/status")
            status = res.json()
            print(f"Iteration {i}: Status: {status.get('status')} ({status.get('progress')}%)")
            
            if status.get('status') == 'completed':
                print("Job completed successfully!")
                return
            elif status.get('status') == 'failed':
                print(f"Job failed: {status.get('error')}")
                return
            
            time.sleep(5)
            
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    test_pipeline()
