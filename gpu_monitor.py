import torch
import threading
import time

def gpu_worker(gpu_id, size=8192):
    device = torch.device(f"cuda:{gpu_id}")
    torch.cuda.set_device(device)

    print(f"[GPU {gpu_id}] {torch.cuda.get_device_name(gpu_id)} started")

    a = torch.randn(size, size, device=device)
    b = torch.randn(size, size, device=device)

    while True:
        c = torch.matmul(a, b)
        torch.cuda.synchronize()
        time.sleep(0.01)

def main():
    if not torch.cuda.is_available():
        print("CUDA not available")
        return

    gpu_count = torch.cuda.device_count()
    print(f"Detected {gpu_count} GPUs")

    threads = []
    for gpu_id in range(gpu_count):
        t = threading.Thread(target=gpu_worker, args=(gpu_id,))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

if __name__ == "__main__":
    main()
