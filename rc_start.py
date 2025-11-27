import RPi.GPIO as GPIO
import time
import threading
import subprocess
from flask import Flask, render_template_string, request, jsonify

# --------------------------
# GPIO CONFIG (BOARD MODE)
# --------------------------
GPIO.setmode(GPIO.BOARD)

IN1 = 29
IN2 = 31
IN3 = 35
IN4 = 37
ENA = 33
ENB = 32

TRIG = 16
ECHO = 18

# Setup motor pins
GPIO.setup(IN1, GPIO.OUT)
GPIO.setup(IN2, GPIO.OUT)
GPIO.setup(IN3, GPIO.OUT)
GPIO.setup(IN4, GPIO.OUT)
GPIO.setup(ENA, GPIO.OUT)
GPIO.setup(ENB, GPIO.OUT)

# Setup ultrasonics
GPIO.setup(TRIG, GPIO.OUT)
GPIO.setup(ECHO, GPIO.IN)

# PWM
pwmA = GPIO.PWM(ENA, 1000)
pwmB = GPIO.PWM(ENB, 1000)
pwmA.start(70)
pwmB.start(70)

motor_lock = threading.Lock()
current_action = "stop"
current_speed = 70
running = True
last_distance = 0

# --------------------------
# ULTRASONIC FUNCTION
# --------------------------
def get_distance():
    try:
        GPIO.output(TRIG, False)
        time.sleep(0.02)

        GPIO.output(TRIG, True)
        time.sleep(0.00001)
        GPIO.output(TRIG, False)

        pulse_start = time.time()
        pulse_end = time.time()

        timeout = time.time() + 0.1  # 100ms timeout

        while GPIO.input(ECHO) == 0:
            pulse_start = time.time()
            if time.time() > timeout:
                return 999

        while GPIO.input(ECHO) == 1:
            pulse_end = time.time()
            if time.time() > timeout:
                return 999

        duration = pulse_end - pulse_start
        distance = round(duration * 17150, 2)
        return distance
    except:
        return 999


# --------------------------
# MOTOR FUNCTIONS
# --------------------------
def stop():
    global current_action
    with motor_lock:
        GPIO.output(IN1, False)
        GPIO.output(IN2, False)
        GPIO.output(IN3, False)
        GPIO.output(IN4, False)
        current_action = "stop"

def forward():
    global current_action
    with motor_lock:
        GPIO.output(IN1, False)
        GPIO.output(IN2, True)
        GPIO.output(IN3, False)
        GPIO.output(IN4, True)
        current_action = "forward"

def backward():
    global current_action
    with motor_lock:
        GPIO.output(IN1, True)
        GPIO.output(IN2, False)
        GPIO.output(IN3, True)
        GPIO.output(IN4, False)
        current_action = "backward"

def left():
    global current_action
    with motor_lock:
        GPIO.output(IN1, False)
        GPIO.output(IN2, True)
        GPIO.output(IN3, True)
        GPIO.output(IN4, False)
        current_action = "left"

def right():
    global current_action
    with motor_lock:
        GPIO.output(IN1, True)
        GPIO.output(IN2, False)
        GPIO.output(IN3, False)
        GPIO.output(IN4, True)
        current_action = "right"

def set_speed(speed):
    global current_speed
    current_speed = max(0, min(100, speed))
    pwmA.ChangeDutyCycle(current_speed)
    pwmB.ChangeDutyCycle(current_speed)


# --------------------------
# SHUTDOWN FUNCTION
# --------------------------
def safe_shutdown():
    """Safely shutdown the Raspberry Pi"""
    global running
    print("=" * 50)
    print("🔴 SAFE SHUTDOWN INITIATED")
    print("=" * 50)
    
    # Stop motors
    running = False
    stop()
    time.sleep(0.5)
    
    # Stop PWM
    pwmA.stop()
    pwmB.stop()
    
    # Cleanup GPIO
    GPIO.cleanup()
    print("✅ GPIO cleaned")
    print("💾 Syncing filesystems...")
    
    # Sync filesystems to prevent corruption
    subprocess.run(['sync'], check=False)
    time.sleep(1)
    
    print("🔌 Shutting down Raspberry Pi...")
    # Initiate shutdown
    subprocess.run(['sudo', 'shutdown', '-h', 'now'], check=False)


# --------------------------
# CAR SAFETY THREAD (AUTO-STOP)
# --------------------------
def safety_loop():
    global running, last_distance
    while running:
        dist = get_distance()
        last_distance = dist

        # Auto-stop logic when object is too close
        if current_action == "forward" and dist < 20:
            stop()
            print("AUTO-STOP: Obstacle detected at", dist, "cm")

        time.sleep(0.1)


# --------------------------
# WEB UI TEMPLATE
# --------------------------
HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>RC Car Controller</title>
<style>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
    -webkit-tap-highlight-color: transparent;
}

body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    overflow: hidden;
    height: 100vh;
    touch-action: none;
}

.container {
    display: flex;
    flex-direction: column;
    height: 100vh;
    padding: 15px;
}

.header {
    text-align: center;
    margin-bottom: 15px;
    position: relative;
}

.header h1 {
    font-size: 24px;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
}

.shutdown-btn {
    position: absolute;
    right: 0;
    top: 50%;
    transform: translateY(-50%);
    background: linear-gradient(145deg, #ef4444, #dc2626);
    border: none;
    padding: 10px 20px;
    border-radius: 10px;
    color: white;
    font-weight: bold;
    cursor: pointer;
    box-shadow: 0 4px 10px rgba(0,0,0,0.3);
    transition: all 0.2s;
    font-size: 14px;
}

.shutdown-btn:hover {
    background: linear-gradient(145deg, #dc2626, #b91c1c);
    transform: translateY(-50%) scale(1.05);
}

.shutdown-btn:active {
    transform: translateY(-50%) scale(0.95);
}

.status-bar {
    display: flex;
    justify-content: space-around;
    background: rgba(255,255,255,0.2);
    border-radius: 15px;
    padding: 10px;
    margin-bottom: 15px;
    backdrop-filter: blur(10px);
}

.status-item {
    text-align: center;
}

.status-label {
    font-size: 12px;
    opacity: 0.8;
}

.status-value {
    font-size: 18px;
    font-weight: bold;
    margin-top: 3px;
}

.controls-container {
    flex: 1;
    display: flex;
    gap: 15px;
}

/* Portrait Mode */
@media (orientation: portrait) {
    .controls-container {
        flex-direction: column;
    }
    
    .joystick-container {
        flex: 1;
    }
    
    .button-controls {
        flex: 1;
    }
    
    .shutdown-btn {
        position: static;
        transform: none;
        margin-top: 10px;
        width: 100%;
    }
    
    .shutdown-btn:hover {
        transform: scale(1.05);
    }
    
    .shutdown-btn:active {
        transform: scale(0.95);
    }
}

/* Landscape Mode */
@media (orientation: landscape) {
    .controls-container {
        flex-direction: row;
    }
    
    .joystick-container {
        flex: 1;
    }
    
    .button-controls {
        flex: 0.8;
    }
}

.joystick-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    background: rgba(255,255,255,0.15);
    border-radius: 20px;
    padding: 20px;
    backdrop-filter: blur(10px);
}

.joystick-wrapper {
    position: relative;
    width: 200px;
    height: 200px;
}

.joystick-base {
    position: absolute;
    width: 100%;
    height: 100%;
    background: rgba(0,0,0,0.3);
    border-radius: 50%;
    border: 3px solid rgba(255,255,255,0.4);
}

.joystick-stick {
    position: absolute;
    width: 80px;
    height: 80px;
    background: radial-gradient(circle, #fff, #ddd);
    border-radius: 50%;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    cursor: pointer;
    touch-action: none;
    box-shadow: 0 5px 15px rgba(0,0,0,0.4);
    transition: box-shadow 0.1s;
}

.joystick-stick:active {
    box-shadow: 0 2px 8px rgba(0,0,0,0.6);
}

.button-controls {
    display: flex;
    flex-direction: column;
    gap: 15px;
}

.direction-buttons {
    flex: 1;
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    grid-template-rows: repeat(3, 1fr);
    gap: 10px;
    background: rgba(255,255,255,0.15);
    border-radius: 20px;
    padding: 20px;
    backdrop-filter: blur(10px);
}

.control-btn {
    background: linear-gradient(145deg, rgba(255,255,255,0.9), rgba(255,255,255,0.7));
    border: none;
    border-radius: 15px;
    font-size: 28px;
    cursor: pointer;
    transition: all 0.2s;
    box-shadow: 0 4px 10px rgba(0,0,0,0.3);
    color: #333;
    font-weight: bold;
    touch-action: manipulation;
}

.control-btn:active {
    transform: scale(0.95);
    box-shadow: 0 2px 5px rgba(0,0,0,0.4);
}

.control-btn:disabled {
    opacity: 0.3;
    cursor: not-allowed;
}

#forwardBtn { grid-column: 2; grid-row: 1; }
#leftBtn { grid-column: 1; grid-row: 2; }
#stopBtn { 
    grid-column: 2; 
    grid-row: 2; 
    background: linear-gradient(145deg, #ff6b6b, #ee5a6f);
    color: white;
}
#rightBtn { grid-column: 3; grid-row: 2; }
#backwardBtn { grid-column: 2; grid-row: 3; }

.speed-control {
    background: rgba(255,255,255,0.15);
    border-radius: 20px;
    padding: 20px;
    backdrop-filter: blur(10px);
}

.speed-label {
    text-align: center;
    margin-bottom: 10px;
    font-weight: bold;
}

.speed-slider {
    width: 100%;
    height: 40px;
    -webkit-appearance: none;
    appearance: none;
    background: rgba(0,0,0,0.3);
    border-radius: 20px;
    outline: none;
}

.speed-slider::-webkit-slider-thumb {
    -webkit-appearance: none;
    appearance: none;
    width: 50px;
    height: 50px;
    background: linear-gradient(145deg, #fff, #ddd);
    border-radius: 50%;
    cursor: pointer;
    box-shadow: 0 4px 10px rgba(0,0,0,0.3);
}

.speed-slider::-moz-range-thumb {
    width: 50px;
    height: 50px;
    background: linear-gradient(145deg, #fff, #ddd);
    border-radius: 50%;
    cursor: pointer;
    border: none;
    box-shadow: 0 4px 10px rgba(0,0,0,0.3);
}

.speed-presets {
    display: flex;
    gap: 10px;
    margin-top: 10px;
}

.preset-btn {
    flex: 1;
    padding: 10px;
    background: rgba(255,255,255,0.2);
    border: 2px solid rgba(255,255,255,0.4);
    border-radius: 10px;
    color: white;
    cursor: pointer;
    font-weight: bold;
    transition: all 0.2s;
}

.preset-btn:active {
    background: rgba(255,255,255,0.4);
}

.active-indicator {
    width: 15px;
    height: 15px;
    background: #4ade80;
    border-radius: 50%;
    display: inline-block;
    margin-left: 5px;
    animation: pulse 1.5s infinite;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}

/* Modal Styles */
.modal {
    display: none;
    position: fixed;
    z-index: 1000;
    left: 0;
    top: 0;
    width: 100%;
    height: 100%;
    background-color: rgba(0,0,0,0.7);
    backdrop-filter: blur(5px);
}

.modal-content {
    background: linear-gradient(145deg, #667eea, #764ba2);
    margin: 15% auto;
    padding: 30px;
    border-radius: 20px;
    width: 90%;
    max-width: 400px;
    text-align: center;
    box-shadow: 0 10px 40px rgba(0,0,0,0.5);
    animation: slideIn 0.3s;
}

@keyframes slideIn {
    from {
        transform: translateY(-50px);
        opacity: 0;
    }
    to {
        transform: translateY(0);
        opacity: 1;
    }
}

.modal-content h2 {
    margin-bottom: 20px;
    font-size: 24px;
}

.modal-content p {
    margin-bottom: 30px;
    font-size: 16px;
    opacity: 0.9;
}

.modal-buttons {
    display: flex;
    gap: 15px;
}

.modal-btn {
    flex: 1;
    padding: 15px;
    border: none;
    border-radius: 10px;
    font-size: 16px;
    font-weight: bold;
    cursor: pointer;
    transition: all 0.2s;
}

.confirm-btn {
    background: linear-gradient(145deg, #ef4444, #dc2626);
    color: white;
}

.confirm-btn:hover {
    background: linear-gradient(145deg, #dc2626, #b91c1c);
    transform: scale(1.05);
}

.cancel-btn {
    background: linear-gradient(145deg, #fff, #ddd);
    color: #333;
}

.cancel-btn:hover {
    background: linear-gradient(145deg, #ddd, #ccc);
    transform: scale(1.05);
}

.shutdown-message {
    display: none;
    position: fixed;
    z-index: 1001;
    left: 50%;
    top: 50%;
    transform: translate(-50%, -50%);
    background: linear-gradient(145deg, #ef4444, #dc2626);
    padding: 40px;
    border-radius: 20px;
    text-align: center;
    box-shadow: 0 10px 40px rgba(0,0,0,0.7);
    animation: fadeIn 0.5s;
}

@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}

.shutdown-message h2 {
    font-size: 28px;
    margin-bottom: 15px;
}

.shutdown-message p {
    font-size: 18px;
    opacity: 0.9;
}

@media (max-width: 600px) {
    .header h1 {
        font-size: 18px;
    }
    
    .joystick-wrapper {
        width: 150px;
        height: 150px;
    }
    
    .joystick-stick {
        width: 60px;
        height: 60px;
    }
    
    .modal-content {
        margin: 30% auto;
    }
}
</style>
</head>
<body>

<div class="container">
    <div class="header">
        <h1>🚗 RC Car Controller</h1>
        <button class="shutdown-btn" onclick="showShutdownModal()">🔌 Shutdown Pi</button>
    </div>

    <div class="status-bar">
        <div class="status-item">
            <div class="status-label">Action</div>
            <div class="status-value" id="actionStatus">STOP</div>
        </div>
        <div class="status-item">
            <div class="status-label">Speed</div>
            <div class="status-value"><span id="speedValue">70</span>%</div>
        </div>
        <div class="status-item">
            <div class="status-label">Distance</div>
            <div class="status-value"><span id="distanceValue">--</span> cm</div>
        </div>
        <div class="status-item">
            <div class="status-label">Status</div>
            <div class="status-value">
                <span id="connectionStatus">
                    <span class="active-indicator"></span>
                </span>
            </div>
        </div>
    </div>

    <div class="controls-container">
        <!-- Joystick Control -->
        <div class="joystick-container">
            <h3 style="margin-bottom: 15px;">Joystick Control</h3>
            <div class="joystick-wrapper">
                <div class="joystick-base"></div>
                <div class="joystick-stick" id="joystick"></div>
            </div>
        </div>

        <!-- Button Controls -->
        <div class="button-controls">
            <div class="direction-buttons">
                <button class="control-btn" id="forwardBtn">⬆️</button>
                <button class="control-btn" id="leftBtn">⬅️</button>
                <button class="control-btn" id="stopBtn">⛔</button>
                <button class="control-btn" id="rightBtn">➡️</button>
                <button class="control-btn" id="backwardBtn">⬇️</button>
            </div>

            <div class="speed-control">
                <div class="speed-label">Speed Control</div>
                <input type="range" min="0" max="100" value="70" class="speed-slider" id="speedSlider">
                <div class="speed-presets">
                    <button class="preset-btn" onclick="setSpeedPreset(30)">🐌 Slow</button>
                    <button class="preset-btn" onclick="setSpeedPreset(70)">🚶 Medium</button>
                    <button class="preset-btn" onclick="setSpeedPreset(100)">🏃 Fast</button>
                </div>
            </div>
        </div>
    </div>
</div>

<!-- Shutdown Confirmation Modal -->
<div id="shutdownModal" class="modal">
    <div class="modal-content">
        <h2>⚠️ Shutdown Raspberry Pi?</h2>
        <p>This will safely shutdown your Raspberry Pi. All motors will stop and GPIO will be cleaned up.</p>
        <p><strong>Are you sure you want to continue?</strong></p>
        <div class="modal-buttons">
            <button class="modal-btn cancel-btn" onclick="hideShutdownModal()">Cancel</button>
            <button class="modal-btn confirm-btn" onclick="confirmShutdown()">Shutdown Now</button>
        </div>
    </div>
</div>

<!-- Shutdown In Progress Message -->
<div id="shutdownMessage" class="shutdown-message">
    <h2>🔴 Shutting Down...</h2>
    <p>Please wait. The Raspberry Pi is safely shutting down.</p>
    <p>You can disconnect power in 30 seconds.</p>
</div>

<script>
// State management
let currentAction = 'stop';
let currentSpeed = 70;
let joystickActive = false;
let updateInterval = null;

// Load saved state
window.addEventListener('load', () => {
    const savedSpeed = localStorage.getItem('rcCarSpeed');
    if (savedSpeed) {
        currentSpeed = parseInt(savedSpeed);
        document.getElementById('speedSlider').value = currentSpeed;
        setSpeed(currentSpeed);
    }
    startStatusUpdates();
});

// Shutdown Modal Functions
function showShutdownModal() {
    document.getElementById('shutdownModal').style.display = 'block';
}

function hideShutdownModal() {
    document.getElementById('shutdownModal').style.display = 'none';
}

function confirmShutdown() {
    hideShutdownModal();
    document.getElementById('shutdownMessage').style.display = 'block';
    
    // Stop all motors first
    sendCommand('stop');
    
    // Clear update interval
    if (updateInterval) {
        clearInterval(updateInterval);
    }
    
    // Send shutdown command to server
    fetch('/api/shutdown', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(response => response.json())
    .then(data => {
        console.log('Shutdown initiated:', data);
    })
    .catch(err => {
        console.error('Shutdown request failed:', err);
    });
}

// Joystick functionality
const joystick = document.getElementById('joystick');
const joystickWrapper = document.querySelector('.joystick-wrapper');
let joystickCenter = { x: 0, y: 0 };
let maxDistance = 60;

function updateJoystickCenter() {
    const rect = joystickWrapper.getBoundingClientRect();
    joystickCenter = {
        x: rect.left + rect.width / 2,
        y: rect.top + rect.height / 2
    };
}

updateJoystickCenter();
window.addEventListener('resize', updateJoystickCenter);

function handleJoystickMove(clientX, clientY) {
    if (!joystickActive) return;

    const deltaX = clientX - joystickCenter.x;
    const deltaY = clientY - joystickCenter.y;
    const distance = Math.sqrt(deltaX * deltaX + deltaY * deltaY);
    const angle = Math.atan2(deltaY, deltaX) * (180 / Math.PI);

    const limitedDistance = Math.min(distance, maxDistance);
    const limitedX = Math.cos(angle * Math.PI / 180) * limitedDistance;
    const limitedY = Math.sin(angle * Math.PI / 180) * limitedDistance;

    joystick.style.transform = `translate(calc(-50% + ${limitedX}px), calc(-50% + ${limitedY}px))`;

    if (limitedDistance > 20) {
        let action = 'stop';
        
        if (angle >= -135 && angle < -45) {
            action = 'forward';
        } else if (angle >= 45 && angle < 135) {
            action = 'backward';
        } else if (angle >= -45 && angle < 45) {
            action = 'right';
        } else {
            action = 'left';
        }
        
        sendCommand(action);
    } else {
        sendCommand('stop');
    }
}

joystick.addEventListener('mousedown', (e) => {
    joystickActive = true;
    updateJoystickCenter();
});

joystick.addEventListener('touchstart', (e) => {
    e.preventDefault();
    joystickActive = true;
    updateJoystickCenter();
});

document.addEventListener('mousemove', (e) => {
    handleJoystickMove(e.clientX, e.clientY);
});

document.addEventListener('touchmove', (e) => {
    if (joystickActive && e.touches.length > 0) {
        e.preventDefault();
        handleJoystickMove(e.touches[0].clientX, e.touches[0].clientY);
    }
});

document.addEventListener('mouseup', () => {
    if (joystickActive) {
        joystickActive = false;
        joystick.style.transform = 'translate(-50%, -50%)';
        sendCommand('stop');
    }
});

document.addEventListener('touchend', () => {
    if (joystickActive) {
        joystickActive = false;
        joystick.style.transform = 'translate(-50%, -50%)';
        sendCommand('stop');
    }
});

// Button controls
document.getElementById('forwardBtn').addEventListener('mousedown', () => sendCommand('forward'));
document.getElementById('forwardBtn').addEventListener('touchstart', (e) => { e.preventDefault(); sendCommand('forward'); });

document.getElementById('backwardBtn').addEventListener('mousedown', () => sendCommand('backward'));
document.getElementById('backwardBtn').addEventListener('touchstart', (e) => { e.preventDefault(); sendCommand('backward'); });

document.getElementById('leftBtn').addEventListener('mousedown', () => sendCommand('left'));
document.getElementById('leftBtn').addEventListener('touchstart', (e) => { e.preventDefault(); sendCommand('left'); });

document.getElementById('rightBtn').addEventListener('mousedown', () => sendCommand('right'));
document.getElementById('rightBtn').addEventListener('touchstart', (e) => { e.preventDefault(); sendCommand('right'); });

document.getElementById('stopBtn').addEventListener('click', () => sendCommand('stop'));

// Stop on button release
['forwardBtn', 'backwardBtn', 'leftBtn', 'rightBtn'].forEach(id => {
    const btn = document.getElementById(id);
    btn.addEventListener('mouseup', () => sendCommand('stop'));
    btn.addEventListener('mouseleave', () => sendCommand('stop'));
    btn.addEventListener('touchend', (e) => { e.preventDefault(); sendCommand('stop'); });
});

// Speed control
document.getElementById('speedSlider').addEventListener('input', (e) => {
    const speed = parseInt(e.target.value);
    setSpeed(speed);
});

function setSpeed(speed) {
    currentSpeed = speed;
    document.getElementById('speedValue').textContent = speed;
    localStorage.setItem('rcCarSpeed', speed);
    
    fetch('/api/speed', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ speed: speed })
    });
}

function setSpeedPreset(speed) {
    document.getElementById('speedSlider').value = speed;
    setSpeed(speed);
}

// Send command to server
function sendCommand(action) {
    if (action === currentAction) return;
    currentAction = action;
    
    document.getElementById('actionStatus').textContent = action.toUpperCase();
    
    fetch('/api/command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command: action })
    });
}

// Status updates
function startStatusUpdates() {
    updateInterval = setInterval(() => {
        fetch('/api/status')
            .then(response => response.json())
            .then(data => {
                document.getElementById('actionStatus').textContent = data.action.toUpperCase();
                document.getElementById('distanceValue').textContent = data.distance;
                currentAction = data.action;
            })
            .catch(err => {
                console.error('Status update failed:', err);
            });
    }, 500);
}

// Cleanup
window.addEventListener('beforeunload', () => {
    sendCommand('stop');
    if (updateInterval) clearInterval(updateInterval);
});
</script>

</body>
</html>
"""


# --------------------------
# FLASK WEB SERVER
# --------------------------
app = Flask(__name__)

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/api/command", methods=["POST"])
def api_command():
    data = request.get_json()
    cmd = data.get("command", "stop")

    if cmd == "forward":
        forward()
    elif cmd == "backward":
        backward()
    elif cmd == "left":
        left()
    elif cmd == "right":
        right()
    elif cmd == "stop":
        stop()

    return jsonify({"status": "ok", "action": current_action})

@app.route("/api/speed", methods=["POST"])
def api_speed():
    data = request.get_json()
    speed = data.get("speed", 70)
    set_speed(speed)
    return jsonify({"status": "ok", "speed": current_speed})

@app.route("/api/status", methods=["GET"])
def api_status():
    return jsonify({
        "action": current_action,
        "speed": current_speed,
        "distance": last_distance
    })

@app.route("/api/shutdown", methods=["POST"])
def api_shutdown():
    """Endpoint to safely shutdown the Raspberry Pi"""
    print("\n" + "=" * 50)
    print("🔴 SHUTDOWN REQUEST RECEIVED FROM WEB UI")
    print("=" * 50)
    
    # Run shutdown in a separate thread to allow response to be sent
    shutdown_thread = threading.Thread(target=safe_shutdown, daemon=False)
    shutdown_thread.start()
    
    return jsonify({
        "status": "shutdown_initiated",
        "message": "Raspberry Pi is shutting down safely..."
    })


# --------------------------
# MAIN ENTRY
# --------------------------
if __name__ == "__main__":
    try:
        threading.Thread(target=safety_loop, daemon=True).start()
        print("=" * 50)
        print("🚗 RC Car Controller Started!")
        print("=" * 50)
        print("Access the UI at: http://<your-pi-ip>:5000")
        print("=" * 50)
        app.run(host="0.0.0.0", port=5000, debug=False)

    except KeyboardInterrupt:
        pass

    finally:
        running = False
        stop()
        pwmA.stop()
        pwmB.stop()
        GPIO.cleanup()
        print("\n✅ EXIT: GPIO cleaned")