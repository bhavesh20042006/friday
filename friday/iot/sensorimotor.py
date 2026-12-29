import psutil
import numpy as np
import time

class EmbodimentInterface:
    """
    Sensorimotor Integration layer.
    Simulates physical embodiment by bridging raw system telemetry into a standardized 
    neural stimulus vector [1x10] for the Cognitive Architecture.
    """
    def __init__(self):
        self.last_perception_time = time.time()
        
    def perceive_environment(self) -> np.ndarray:
        """
        Gathers system-level metrics to construct a 1x10 sensory vector.
        Vector layout: [cpu, ram, disk, net_sent, net_recv, audio_sim, visual_sim, temp_sim, time_delta, bias]
        """
        cpu = psutil.cpu_percent() / 100.0
        ram = psutil.virtual_memory().percent / 100.0
        disk = psutil.disk_usage('/').percent / 100.0
        
        # Simulated or normalized network traffic
        net_io = psutil.net_io_counters()
        net_sent = min(net_io.bytes_sent / 1e9, 1.0) # Normalized to 1GB max
        net_recv = min(net_io.bytes_recv / 1e9, 1.0)
        
        # Simulated external sensors (0.0 to 1.0)
        audio_sim = np.random.uniform(0.0, 0.5) 
        visual_sim = np.random.uniform(0.0, 0.8)
        temp_sim = 0.5 # Baseline simulated temperature
        
        # Temporal awareness
        current_time = time.time()
        time_delta = min(current_time - self.last_perception_time, 1.0)
        self.last_perception_time = current_time
        
        bias = 1.0

        # Construct the 1x10 tensor
        stimulus = np.array([[
            cpu, ram, disk, net_sent, net_recv, 
            audio_sim, visual_sim, temp_sim, time_delta, bias
        ]], dtype=np.float32)
        
        return stimulus
