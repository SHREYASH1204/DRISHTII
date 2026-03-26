# Crowd Density Alert System - Detailed Explanation

## Overview
This system uses computer vision to detect crowd density and trigger alerts when dangerous situations are detected. It uses background subtraction to identify moving people and calculates density metrics to determine alert conditions.

---

## 1. DENSITY CALCULATION

### Step-by-Step Process:

#### **Step 1: Background Subtraction** (Line 523, 557)
```python
fgbg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=36, detectShadows=True)
fgmask = fgbg.apply(roi_frame)
fgmask = cv2.medianBlur(fgmask, 5)
```

**What happens:**
- Uses MOG2 (Mixture of Gaussians) algorithm to learn the background
- Compares each frame to the learned background
- Pixels that differ significantly are marked as "foreground" (moving objects/people)
- `fgmask` is a binary image: white pixels = moving objects, black = background
- Median blur removes noise (5x5 kernel)

**Parameters:**
- `history=500`: Uses last 500 frames to learn background
- `varThreshold=36`: Sensitivity threshold for detecting foreground
- `detectShadows=True`: Distinguishes shadows from actual objects

#### **Step 2: Calculate Global Density** (Line 559)
```python
density = np.count_nonzero(fgmask > 127) / (w*h)
```

**Formula:**
```
Density = (Number of foreground pixels) / (Total ROI pixels)
```

**Explanation:**
- Counts pixels with value > 127 (foreground pixels in the mask)
- Divides by total pixels in ROI (width × height)
- Result: **0.0 to 1.0** (0% to 100% of frame occupied by moving objects)
- Example: If 18,000 pixels are foreground out of 100,000 total → density = 0.18 (18%)

#### **Step 3: Zone-Based Density Analysis** (Lines 562-575)
```python
zone_size = 100  # pixels
zones_x = w // zone_size
zones_y = h // zone_size
```

**What happens:**
- Divides ROI into a grid of 100×100 pixel zones
- Calculates density for each zone separately
- Creates `zone_densities[]` array with density per zone

**Formula per zone:**
```
zone_density[i] = (foreground_pixels_in_zone[i]) / (zone_area)
```

**Purpose:** Identifies if crowding is localized (few zones) or widespread (many zones)

#### **Step 4: Critical Zone Detection** (Lines 577-591)
```python
critical_density = np.mean([zone_densities[idx] for idx in critical_zones])
```

**What happens:**
- Identifies center zone(s) of the frame (most critical for exits/entrances)
- If frame has ≥3×3 zones: uses center zone (index = 1×zones_x + 1)
- Otherwise: uses middle zone based on dimensions
- Calculates average density in critical zone(s)

**Why:** Center areas are often exits/entrances - congestion here is most dangerous

---

## 2. THRESHOLDS CONFIGURATION

### Your Current Thresholds:

| Threshold | Value | Purpose |
|-----------|-------|---------|
| `R_MEAN` | **60** | Rolling window size for trend analysis (last 60 frames) |
| `Z_THRESH` | **3.5** | Z-score threshold for spike detection (statistical outlier) |
| `PERSISTENT_THRESH` | **0.18** | Density threshold for sustained congestion (18% of frame) |
| `PERSISTENT_FRAMES` | **45** | Frames needed to trigger sustained alert (~1.5 sec at 30fps) |
| `ACCEL_WINDOW` | **15** | Window size for acceleration calculation (last 15 frames) |
| `ACCEL_THRESH` | **0.001** | Acceleration threshold for yellow alert (rate of change) |
| `ALERT_NOTIFICATION_SECONDS` | **2** | Wait time before sending RED alert notification |
| `YELLOW_ALERT_NOTIFICATION_SECONDS` | **3** | Wait time before sending YELLOW alert notification |

### Hardcoded Thresholds (in code):

| Threshold | Value | Purpose |
|-----------|-------|---------|
| Critical Zone RED Alert | **0.22** | Center zone density > 22% triggers immediate RED alert |
| Critical Zone YELLOW Alert | **0.13** | Center zone density > 13% with acceleration triggers YELLOW |
| Critical Acceleration | **0.01** | Acceleration > 0.01 in center zone triggers YELLOW alert |
| Zone High Density | **0.15** | Zone density > 15% considered "crowded" |
| Max Zone Density | **0.25** | At least one zone must exceed 25% for sustained alert |
| Crowded Zones (Spike) | **≥3** | Need ≥3 crowded zones for spike alert |
| Crowded Zones (Sustained) | **≥4** | Need ≥4 crowded zones for sustained alert |
| Crowded Zones (Yellow) | **≥2** | Need ≥2 crowded zones for yellow alert |

---

## 3. ALERT TYPES & TRIGGERING LOGIC

### **RED ALERTS** (Emergency - Immediate Action Required)

The system triggers RED alerts when ANY of these conditions are met:

#### **A. SPIKE ALERT** (Lines 625-633)
**Trigger Condition:**
```python
if z > Z_THRESH and crowded_zones >= 3:
    spike_alert = True
```

**Calculation:**
1. Calculate mean (μ) and standard deviation (σ) of last 60 density values
2. Calculate Z-score: `z = (current_density - μ) / σ`
3. Check if Z-score > 3.5 (current density is 3.5 standard deviations above average)
4. AND at least 3 zones have density > 0.15

**What it detects:** Sudden, unexpected surge in crowd density (e.g., people rushing in)

**Example:**
- Average density: 0.10 (10%)
- Standard deviation: 0.02
- Current density: 0.18 (18%)
- Z-score = (0.18 - 0.10) / 0.02 = 4.0 > 3.5 ✓
- Crowded zones: 4 ≥ 3 ✓
- **→ SPIKE ALERT TRIGGERED**

#### **B. SUSTAINED ALERT** (Lines 634-643)
**Trigger Condition:**
```python
if density > PERSISTENT_THRESH and crowded_zones >= 4 and max_zone_density > 0.25:
    persistent_counter += 1
if persistent_counter >= PERSISTENT_FRAMES:
    sustain_alert = True
```

**Calculation:**
1. Check if global density > 0.18 (18%)
2. AND at least 4 zones have density > 0.15
3. AND at least one zone has density > 0.25
4. If all true: increment counter
5. If counter reaches 45 frames (sustained for ~1.5 seconds): trigger alert

**What it detects:** Prolonged high-density situation (dangerous sustained crowding)

**Example:**
- Global density: 0.20 (20%) > 0.18 ✓
- Crowded zones: 5 ≥ 4 ✓
- Max zone density: 0.28 > 0.25 ✓
- Sustained for 45+ frames ✓
- **→ SUSTAINED ALERT TRIGGERED**

#### **C. CRITICAL ZONE ALERT** (Lines 608-613)
**Trigger Condition:**
```python
if critical_density > 0.22:
    critical_alert = True
```

**Calculation:**
1. Calculate average density in center/critical zone(s)
2. If critical zone density > 0.22 (22%): immediate RED alert

**What it detects:** Congestion at exits/entrances (most dangerous - can cause stampedes)

**Example:**
- Center zone density: 0.25 (25%) > 0.22 ✓
- **→ CRITICAL ALERT TRIGGERED** (regardless of global density)

---

### **YELLOW ALERTS** (Early Warning - Monitor Closely)

#### **A. ACCELERATION-BASED YELLOW ALERT** (Lines 644-653)
**Trigger Condition:**
```python
if accel > ACCEL_THRESH and crowded_zones >= 2:
    accel_alert = True
```

**Calculation:**
1. Get last 15 density values (ACCEL_WINDOW)
2. Split into two windows:
   - Previous window: densities[-(15+2):-2] (frames -17 to -2)
   - Current window: densities[-15:] (last 15 frames)
3. Calculate rate of change for each:
   - `d1 = diff(previous_window)` (rate of change in previous period)
   - `d2 = diff(current_window)` (rate of change in current period)
4. Calculate acceleration: `accel = mean(d2) - mean(d1)`
5. If acceleration > 0.001 AND ≥2 zones crowded: trigger

**Formula:**
```
acceleration = mean(rate_of_change_current) - mean(rate_of_change_previous)
```

**What it detects:** Crowd density is **increasing at an accelerating rate** (early warning)

**Example:**
- Previous window: density increasing at 0.0005 per frame
- Current window: density increasing at 0.0015 per frame
- Acceleration = 0.0015 - 0.0005 = 0.001 > 0.001 ✓
- Crowded zones: 3 ≥ 2 ✓
- **→ YELLOW ALERT TRIGGERED**

#### **B. CRITICAL ZONE YELLOW ALERT** (Lines 614-618)
**Trigger Condition:**
```python
if crit_accel > 0.01 and critical_density > 0.13:
    critical_yellow_alert = True
```

**Calculation:**
1. Track critical zone density history
2. Calculate acceleration in critical zone (same method as above)
3. If critical zone acceleration > 0.01 AND critical density > 0.13: trigger

**What it detects:** Rapid crowd surge in center/exit area (early warning before it becomes critical)

---

## 4. ALERT TIMING & NOTIFICATION

### **Alert State Machine:**

```
NO ALERT → YELLOW ALERT → RED ALERT
   ↑            ↓              ↓
   └────────────┴──────────────┘
         (Reset when conditions clear)
```

### **Notification Timing:**

1. **Alert Detection:** System detects alert condition
2. **Wait Period:**
   - RED: Wait 2 seconds (`ALERT_NOTIFICATION_SECONDS`)
   - YELLOW: Wait 3 seconds (`YELLOW_ALERT_NOTIFICATION_SECONDS`)
3. **Video Recording:** Records last 5 seconds from buffer (`VIDEO_CLIP_DURATION`)
4. **Notification Sent:** 
   - Sound alert (Windows beep)
   - System notification (Toast/MessageBox)
   - Email alert
   - Mobile alert (stored in database)
   - Firebase sync (if available)

### **Mobile Monitoring Mode:**
- If using IP webcam: `MOBILE_IMMEDIATE_ALERT = True`
- Alerts sent immediately (no wait period)
- 30-second cooldown between alerts to prevent spam

---

## 5. COMPLETE FLOW DIAGRAM (Quick Reference)

```
For each frame:
│
├─> Extract ROI (Region of Interest)
│
├─> Background Subtraction → fgmask (foreground mask)
│
├─> Calculate Global Density = foreground_pixels / total_pixels
│
├─> Divide into Zones (100×100 pixels each)
│   └─> Calculate zone_densities[]
│
├─> Identify Critical Zone (center)
│   └─> Calculate critical_density
│
├─> Update History
│   ├─> dens_rolling (last 60 densities)
│   ├─> densities[] (all densities)
│   └─> crit_density_hist (critical zone history)
│
├─> Calculate Metrics
│   ├─> crowded_zones = count(zones with density > 0.15)
│   ├─> max_zone_density = max(zone_densities)
│   ├─> avg_zone_density = mean(zone_densities)
│   ├─> z_score = (density - mean(dens_rolling)) / std(dens_rolling)
│   └─> acceleration = mean(diff(current_window)) - mean(diff(previous_window))
│
├─> Check RED Alert Conditions
│   ├─> SPIKE: z_score > 3.5 AND crowded_zones >= 3
│   ├─> SUSTAINED: density > 0.18 AND crowded_zones >= 4 AND max_zone > 0.25 (for 45 frames)
│   └─> CRITICAL: critical_density > 0.22
│
├─> Check YELLOW Alert Conditions
│   ├─> ACCEL: acceleration > 0.001 AND crowded_zones >= 2
│   └─> CRITICAL_YELLOW: crit_accel > 0.01 AND critical_density > 0.13
│
└─> Trigger Alert (if conditions met)
    ├─> Record video (last 5 seconds)
    ├─> Play sound
    ├─> Show notification
    ├─> Send email
    ├─> Store in database
    └─> Sync to Firebase
```

---

## 6. WHY THESE FORMULAS? - MATHEMATICAL & STATISTICAL REASONING

### **6.1 Why Z-Score for Spike Detection?**

**The Problem:**
- Different locations have different "normal" crowd densities
- A shopping mall might have 15% normal density, while a library has 5%
- We need a method that adapts to each location's baseline

**Why Z-Score?**
Z-score is a **statistical standardization** technique that measures how many standard deviations a value is from the mean. It's perfect for detecting anomalies because:

1. **Location-Independent:** Works regardless of baseline density
   - If normal = 5% and spike = 15%, z-score detects it
   - If normal = 15% and spike = 25%, z-score also detects it

2. **Statistical Significance:** 
   - Z-score > 3.5 means the event is in the **top 0.02%** of occurrences
   - This is extremely rare (less than 1 in 5000 chance)
   - Perfect for detecting true emergencies vs. normal fluctuations

3. **Adaptive Threshold:**
   - Automatically adjusts to location's variance
   - High-variance locations (e.g., train stations) need larger spikes
   - Low-variance locations (e.g., offices) catch smaller spikes

**Mathematical Foundation:**
```
z = (X - μ) / σ

Where:
- X = current density (observed value)
- μ = mean of last 60 densities (expected/normal value)
- σ = standard deviation (measure of variability)

Interpretation:
- z = 0: Current density equals average (normal)
- z = 1: Current density is 1σ above average (slightly high)
- z = 2: Current density is 2σ above average (unusual)
- z = 3.5: Current density is 3.5σ above average (EXTREMELY RARE - emergency!)
```

**Why 3.5 Standard Deviations?**
- **68%** of data falls within 1σ (normal variation)
- **95%** of data falls within 2σ (unusual but acceptable)
- **99.7%** of data falls within 3σ (very unusual)
- **99.98%** of data falls within 3.5σ (EXTREMELY RARE - likely emergency)

**Real-World Example:**
```
Location: Train Station Platform
Normal operation: μ = 0.12 (12%), σ = 0.03 (3%)

Frame 1-60: Normal crowd, density varies 0.09-0.15
Frame 61: Sudden rush, density = 0.24 (24%)

Z-score = (0.24 - 0.12) / 0.03 = 4.0

This means:
- Current density is 4 standard deviations above normal
- Probability of this happening by chance: < 0.01%
- Conclusion: This is NOT normal variation - it's an emergency!
```

---

### **6.2 Why Acceleration for Yellow Alerts?**

**The Problem:**
- We need to detect when crowd is **building up rapidly** (early warning)
- Simple density threshold catches it too late (when already dangerous)
- Rate of change alone isn't enough (constant rate = normal, accelerating rate = dangerous)

**Why Acceleration?**
Acceleration measures the **rate of change of the rate of change** - it detects when density is increasing **faster and faster**, which indicates an impending emergency.

**Mathematical Foundation:**
```
In physics:
- Position → Velocity (rate of change) → Acceleration (rate of change of velocity)

In crowd monitoring:
- Density → Rate of Change (how fast density increases) → Acceleration (how fast the rate is increasing)

Formula:
acceleration = mean(rate_current) - mean(rate_previous)

Where:
- rate_current = how fast density is increasing NOW
- rate_previous = how fast density was increasing BEFORE
- acceleration > 0 = density is increasing FASTER (dangerous trend)
```

**Why This Matters:**
1. **Early Warning:** Catches problems before they become critical
   - Density might be 10% (safe), but accelerating rapidly
   - Without acceleration, we'd wait until 18% (dangerous)
   - With acceleration, we warn at 10% when trend shows it will reach 18%

2. **Distinguishes Normal vs. Dangerous Growth:**
   - **Normal:** Density increases at constant rate (acceleration ≈ 0)
     - Example: Gradual arrival of people over time
   - **Dangerous:** Density increases at accelerating rate (acceleration > 0.001)
     - Example: People rushing in, panic spreading

3. **Predictive Power:**
   - If acceleration is high, density will likely reach dangerous levels soon
   - Gives time to respond before emergency occurs

**Real-World Example:**
```
Scenario: Concert venue, doors just opened

Frames 1-15: People entering normally
  Density: 0.05 → 0.08 → 0.10 → 0.12 → 0.14
  Rate of change: ~0.0006 per frame (constant)
  Acceleration: ~0 (rate is constant)

Frames 16-30: Rush begins (someone shouts "fire!")
  Density: 0.14 → 0.16 → 0.19 → 0.23 → 0.28
  Rate of change: ~0.0009 per frame (increasing!)
  Acceleration: 0.0009 - 0.0006 = 0.0003 > 0.001? Not yet...

Frames 31-45: Panic spreads
  Density: 0.28 → 0.32 → 0.37 → 0.42 → 0.48
  Rate of change: ~0.0015 per frame (much faster!)
  Acceleration: 0.0015 - 0.0009 = 0.0006 > 0.001 ✓
  
  → YELLOW ALERT TRIGGERED (early warning before density reaches 0.18 threshold)
```

**Why Two Windows?**
- **Previous window:** Establishes baseline rate of change
- **Current window:** Shows current rate of change
- **Difference:** Shows if rate is accelerating (positive) or decelerating (negative)

---

### **6.3 Why Background Subtraction (MOG2)?**

**The Problem:**
- Need to identify moving people/objects in video
- Static background (walls, floors) should be ignored
- Lighting changes, shadows, and camera movement complicate detection

**Why MOG2 (Mixture of Gaussians)?**
MOG2 is a statistical background modeling algorithm that:

1. **Learns Background Automatically:**
   - Observes frames over time (history=500)
   - Builds statistical model of what "background" looks like
   - Each pixel is modeled as a mixture of Gaussian distributions

2. **Handles Multiple Scenarios:**
   - **Static background:** Single Gaussian per pixel
   - **Moving background (trees, flags):** Multiple Gaussians per pixel
   - **Shadows:** Can distinguish shadows from foreground (detectShadows=True)

3. **Adaptive:**
   - Continuously updates background model
   - Handles gradual lighting changes
   - Recovers from temporary occlusions

**Mathematical Foundation:**
```
For each pixel, MOG2 maintains:
- Multiple Gaussian distributions (typically 3-5)
- Each Gaussian has: mean (color), variance (variability), weight (importance)

Classification:
- If pixel value matches a "background" Gaussian → background
- If pixel value doesn't match any background Gaussian → foreground (moving object)
```

**Why Not Simple Frame Differencing?**
- Frame differencing: Compare frame N to frame N-1
  - Problem: Leaves "ghosts" where objects were
  - Problem: Sensitive to lighting changes
- MOG2: Compare frame N to learned background model
  - Solution: No ghosts (background model is stable)
  - Solution: Adapts to lighting changes

---

### **6.4 Why Zone-Based Analysis?**

**The Problem:**
- Global density might be low, but one area could be dangerously crowded
- Need to detect localized congestion (e.g., exit blocked)

**Why Zones?**
1. **Spatial Awareness:**
   - Identifies WHERE crowding occurs, not just how much
   - Critical zones (exits) can trigger alerts even if global density is low

2. **Reduces False Positives:**
   - Requires multiple zones to be crowded (not just one)
   - Prevents alerts from single large object (e.g., vehicle)

3. **Distribution Analysis:**
   - Even density across zones = normal
   - Concentrated density in few zones = dangerous (bottleneck)

**Why 100×100 Pixel Zones?**
- **Too small (e.g., 50×50):** Too many zones, computationally expensive, noisy
- **Too large (e.g., 200×200):** Loses spatial resolution, misses localized problems
- **100×100:** Good balance - captures local patterns without excessive computation

---

### **6.5 Why Critical Zone Detection?**

**The Problem:**
- Exits and entrances are most dangerous when congested
- Global density might be safe, but exit congestion can cause stampedes

**Why Separate Critical Zone Logic?**
- **Immediate Response:** Critical zone alerts bypass other checks
- **Lower Threshold:** 0.22 for critical zone vs. 0.18 for global (but triggers immediately)
- **Real-World Safety:** Exit congestion is more dangerous than general crowding

**Mathematical Reasoning:**
```
Critical Zone Alert = critical_density > 0.22

Why 0.22 (22%)?
- Based on safety studies: 20-25% density at exits is dangerous
- Lower than global threshold (0.18) because:
  - Exit congestion spreads quickly
  - No time to wait for sustained period
  - Immediate action required
```

---

## 7. KEY FORMULAS SUMMARY

### **Density Calculation:**
```
Global Density = (Foreground Pixels) / (Total ROI Pixels)
Zone Density[i] = (Foreground Pixels in Zone[i]) / (Zone[i] Area)
Critical Density = mean(Zone Densities in Critical Zones)
```

### **Z-Score (Spike Detection):**
```
μ = mean(last 60 densities)
σ = std(last 60 densities)
z = (current_density - μ) / σ
```

### **Acceleration (Yellow Alert):**
```
prev_window = densities[-(ACCEL_WINDOW+2):-2]
curr_window = densities[-ACCEL_WINDOW:]
d1 = diff(prev_window)  # Rate of change in previous period
d2 = diff(curr_window)  # Rate of change in current period
acceleration = mean(d2) - mean(d1)
```

### **Critical Zone Acceleration:**
```
crit_prev = crit_density_hist[-(ACCEL_WINDOW+2):-2]
crit_curr = crit_density_hist[-ACCEL_WINDOW:]
crit_d1 = diff(crit_prev)
crit_d2 = diff(crit_curr)
crit_accel = mean(crit_d2) - mean(crit_d1)
```

---

## 7. COMPLETE VIDEO PROCESSING EXAMPLE - FRAME BY FRAME

Let's walk through a complete example of processing a video from start to finish, showing what happens at each step.

### **Video Scenario:**
- **Location:** Shopping mall entrance
- **Video:** 30 FPS, 640×480 resolution
- **ROI:** Full frame (640×480 pixels)
- **Duration:** 10 seconds (300 frames)
- **Event:** Sudden rush of people entering (panic situation)

---

### **INITIALIZATION (Before Frame Processing)**

**Step 1: Setup Background Subtractor**
```python
fgbg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=36, detectShadows=True)
```
- Creates MOG2 background model
- Will learn background over first ~500 frames
- Ready to detect foreground objects

**Step 2: Initialize Data Structures**
```python
dens_rolling = deque(maxlen=60)  # Last 60 densities
densities = []                   # All densities
timestamps = []                  # All timestamps
frames_buffer = deque(maxlen=150)  # Last 5 seconds (30fps × 5)
```
- `dens_rolling`: Rolling window for Z-score calculation
- `densities`: Complete history for acceleration
- `frames_buffer`: Stores frames for emergency video recording

**Step 3: Parse ROI**
```python
roi = (0, 0, 640, 480)  # Full frame: x=0, y=0, width=640, height=480
```

---

### **FRAME-BY-FRAME PROCESSING**

#### **FRAME 1 (t = 0.00s) - Learning Background**

**Input:** Original video frame showing empty entrance

**Processing:**
1. **Extract ROI:**
   ```python
   roi_frame = frame[0:480, 0:640]  # Full frame
   ```

2. **Background Subtraction:**
   ```python
   fgmask = fgbg.apply(roi_frame)
   fgmask = cv2.medianBlur(fgmask, 5)
   ```
   - **Result:** Mostly black mask (no foreground yet)
   - Background model is learning

3. **Calculate Density:**
   ```python
   foreground_pixels = np.count_nonzero(fgmask > 127)  # = 0 (no movement)
   density = 0 / (640 * 480) = 0.0
   ```
   - **Density = 0.0** (0% - empty)

4. **Update History:**
   ```python
   dens_rolling.append(0.0)  # [0.0]
   densities.append(0.0)      # [0.0]
   timestamps.append(0.0)    # [0.0]
   ```

5. **Zone Analysis:**
   ```python
   zones_x = 640 // 100 = 6 zones
   zones_y = 480 // 100 = 4 zones
   Total zones = 6 × 4 = 24 zones
   ```
   - Each zone: 100×100 pixels
   - All zone densities = 0.0 (empty)

6. **Critical Zone:**
   ```python
   critical_idx = 1 * 6 + 1 = 7  # Center zone
   critical_density = 0.0
   ```

7. **Alert Check:**
   - No alerts (density too low, no history yet)

**Output:** Density = 0.0, No alerts

---

#### **FRAMES 2-30 (t = 0.03s - 1.00s) - Normal Operation**

**Input:** People entering normally, scattered across entrance

**Processing (Frame 15 example, t = 0.50s):**

1. **Background Subtraction:**
   - Background model has learned static elements (walls, floor)
   - Detects 5 people moving
   - **fgmask:** White blobs where people are

2. **Calculate Density:**
   ```python
   foreground_pixels = 12,500  # Pixels occupied by 5 people
   density = 12,500 / (640 * 480) = 0.041 (4.1%)
   ```

3. **Update History:**
   ```python
   dens_rolling = [0.0, 0.01, 0.02, ..., 0.041]  # Last 15 values
   densities = [0.0, 0.01, 0.02, ..., 0.041]       # All 15 values
   ```

4. **Zone Analysis:**
   - People distributed across zones 2, 5, 8, 11, 14
   - Zone densities: [0.0, 0.08, 0.0, 0.0, 0.12, 0.0, ...]
   - Crowded zones (density > 0.15): 0 zones
   - Max zone density: 0.12

5. **Calculate Statistics:**
   ```python
   # Z-score (need 60 frames, only have 15 - not calculated yet)
   # Acceleration (need 17 frames, only have 15 - not calculated yet)
   ```

6. **Alert Check:**
   - Density (0.041) < PERSISTENT_THRESH (0.18) ✓
   - Crowded zones (0) < 3 ✓
   - **No alerts**

**Output:** Density = 0.041, No alerts

---

#### **FRAMES 31-60 (t = 1.03s - 2.00s) - Building Baseline**

**Input:** Normal crowd continues, density gradually increases

**Processing (Frame 60 example, t = 2.00s):**

1. **Background Subtraction:**
   - 12 people now in frame
   - Background model fully learned

2. **Calculate Density:**
   ```python
   foreground_pixels = 28,000
   density = 28,000 / 307,200 = 0.091 (9.1%)
   ```

3. **Update History:**
   ```python
   dens_rolling = [0.041, 0.045, ..., 0.091]  # Last 60 values
   # Now we have 60 frames - can calculate Z-score!
   ```

4. **Calculate Z-Score:**
   ```python
   μ = mean(dens_rolling) = 0.065  # Average density over last 60 frames
   σ = std(dens_rolling) = 0.018   # Standard deviation
   z = (0.091 - 0.065) / 0.018 = 1.44
   ```
   - Z-score = 1.44 < 3.5 (not a spike)

5. **Zone Analysis:**
   - Crowded zones: 2 zones (density > 0.15)
   - Max zone density: 0.17

6. **Alert Check:**
   - Z-score (1.44) < Z_THRESH (3.5) ✓
   - Density (0.091) < PERSISTENT_THRESH (0.18) ✓
   - **No alerts**

**Output:** Density = 0.091, Z-score = 1.44, No alerts

---

#### **FRAMES 61-75 (t = 2.03s - 2.50s) - Sudden Rush Begins**

**Input:** Panic situation - people start rushing in rapidly

**Processing (Frame 75 example, t = 2.50s):**

1. **Background Subtraction:**
   - 25 people rushing in
   - Many overlapping, creating large foreground blobs

2. **Calculate Density:**
   ```python
   foreground_pixels = 65,000
   density = 65,000 / 307,200 = 0.212 (21.2%)
   ```

3. **Update History:**
   ```python
   dens_rolling.append(0.212)  # Now contains: [0.065, ..., 0.212]
   ```

4. **Calculate Z-Score:**
   ```python
   μ = mean(dens_rolling) = 0.072  # Updated average
   σ = std(dens_rolling) = 0.035   # Higher variance now
   z = (0.212 - 0.072) / 0.035 = 4.0
   ```
   - **Z-score = 4.0 > 3.5** ✓ (STATISTICAL SPIKE DETECTED!)

5. **Zone Analysis:**
   - Zones: 24 total zones
   - Zone densities: [0.18, 0.22, 0.19, 0.25, 0.21, ...]
   - Crowded zones (density > 0.15): **8 zones** ≥ 3 ✓
   - Max zone density: 0.25

6. **Calculate Acceleration:**
   ```python
   # Need 17 frames for acceleration
   prev_window = densities[-17:-2]  # Frames 59-73
   curr_window = densities[-15:]    # Frames 61-75
   
   # Calculate rates of change
   d1 = diff(prev_window)  # [0.0002, 0.0003, 0.0004, ...]
   d2 = diff(curr_window)  # [0.0008, 0.0012, 0.0015, ...]
   
   accel = mean(d2) - mean(d1) = 0.0012 - 0.0003 = 0.0009
   ```
   - Acceleration = 0.0009 < 0.001 (not yet accelerating enough for yellow)

7. **Critical Zone:**
   ```python
   critical_density = 0.23  # Center zone
   ```
   - Critical density (0.23) > 0.22 ✓

8. **Alert Check:**
   ```python
   spike_alert = (z > 3.5) and (crowded_zones >= 3)
                = (4.0 > 3.5) and (8 >= 3)
                = True and True
                = True ✓
   
   critical_alert = (critical_density > 0.22)
                   = (0.23 > 0.22)
                   = True ✓
   
   alert = spike_alert or critical_alert = True
   ```
   - **RED ALERT DETECTED!**

9. **Alert State:**
   ```python
   alert_active = True
   alert_start_time = 2.50  # seconds
   alert_type = "SPIKE"
   recording_emergency = True
   ```

**Output:** 
- Density = 0.212 (21.2%)
- Z-score = 4.0
- **RED ALERT TRIGGERED (SPIKE)**
- Emergency recording started

---

#### **FRAMES 76-90 (t = 2.53s - 3.00s) - Alert Active, Waiting for Notification**

**Input:** Crowd continues to surge, density increasing

**Processing (Frame 90 example, t = 3.00s):**

1. **Calculate Density:**
   ```python
   density = 0.245 (24.5%)  # Still increasing
   ```

2. **Alert Check:**
   ```python
   alert_active = True  # Still active
   time_since_alert = 3.00 - 2.50 = 0.50 seconds
   ```
   - Need to wait 2 seconds before sending notification
   - 0.50s < 2.0s → **Still waiting**

3. **Frame Buffer:**
   ```python
   frames_buffer.append(roi_frame)  # Storing frames for video
   # Buffer now contains frames 76-90 (last 0.5 seconds)
   ```

**Output:** Alert active, waiting for notification threshold

---

#### **FRAME 105 (t = 3.50s) - Notification Threshold Reached**

**Input:** Crowd density still high

**Processing:**

1. **Check Notification Timing:**
   ```python
   time_since_alert = 3.50 - 2.50 = 1.00 seconds
   # Still < 2.0 seconds, wait...
   ```

**Output:** Still waiting...

---

#### **FRAME 135 (t = 4.50s) - SEND RED ALERT NOTIFICATION**

**Input:** Crowd density peaked, starting to stabilize

**Processing:**

1. **Check Notification Timing:**
   ```python
   time_since_alert = 4.50 - 2.50 = 2.00 seconds
   ```
   - **2.00s ≥ 2.0s** ✓ → **SEND NOTIFICATION!**

2. **Create Emergency Video:**
   ```python
   timestamp_str = "20241215_143022"  # Example timestamp
   video_filename = "red_alert_20241215_143022.mp4"
   
   # Record last 5 seconds from buffer
   frames_buffer contains frames 90-135 (last 1.5 seconds)
   # Actually, buffer has max 150 frames (5 seconds at 30fps)
   # So it contains frames 0-135 (all frames since start)
   record_emergency_video(list(frames_buffer), video_filename, fps=30)
   ```

3. **Send Alert:**
   ```python
   send_offline_alert(
       video_filename,
       "[RED ALERT VIDEO] SPIKE detected at 4.50s in live_camera!",
       "RED",
       current_location
   )
   ```
   - Plays sound: Triple beep pattern
   - Shows notification: "🚨 URGENT: Crowd Emergency Detected!"
   - Sends email with video attachment
   - Stores in database for mobile access
   - Syncs to Firebase (if available)

4. **Mark as Sent:**
   ```python
   email_sent = True
   ```

**Output:** 
- **RED ALERT NOTIFICATION SENT**
- Video saved: `red_alert_20241215_143022.mp4`
- All alert mechanisms triggered

---

#### **FRAMES 136-200 (t = 4.53s - 6.67s) - Alert Continues**

**Input:** Crowd density remains high but stable

**Processing:**

1. **Density:**
   ```python
   density = 0.22 (22%)  # High but stable
   ```

2. **Alert Check:**
   ```python
   # Still meets alert conditions
   alert_active = True
   email_sent = True  # Already sent, won't send again
   ```

**Output:** Alert active, notification already sent

---

#### **FRAMES 201-250 (t = 6.70s - 8.33s) - Crowd Disperses**

**Input:** People start leaving, density decreasing

**Processing (Frame 250 example, t = 8.33s):**

1. **Calculate Density:**
   ```python
   density = 0.12 (12%)  # Decreasing
   ```

2. **Calculate Z-Score:**
   ```python
   μ = mean(dens_rolling) = 0.15  # Updated average
   σ = std(dens_rolling) = 0.042
   z = (0.12 - 0.15) / 0.042 = -0.71
   ```
   - Z-score = -0.71 (below average, not a spike)

3. **Zone Analysis:**
   - Crowded zones: 1 zone < 3
   - Max zone density: 0.16

4. **Alert Check:**
   ```python
   spike_alert = False  # z < 3.5
   sustain_alert = False  # density < 0.18
   critical_alert = False  # critical_density < 0.22
   
   alert = False
   ```

5. **Reset Alert State:**
   ```python
   alert_active = False
   alert_start_time = None
   email_sent = False
   recording_emergency = False
   ```

**Output:** 
- Density = 0.12
- **ALERT CLEARED** - Situation normalized

---

### **SUMMARY OF VIDEO PROCESSING**

**Timeline:**
- **0.00s - 2.00s:** Normal operation, density 0-9%
- **2.00s - 2.50s:** Sudden rush begins
- **2.50s:** **RED ALERT DETECTED** (Z-score = 4.0, Spike)
- **2.50s - 4.50s:** Alert active, waiting for notification
- **4.50s:** **NOTIFICATION SENT** (after 2-second wait)
- **4.50s - 6.67s:** Alert continues, density high
- **6.67s - 8.33s:** Crowd disperses
- **8.33s:** **ALERT CLEARED** (density normalized)

**Key Metrics:**
- **Peak Density:** 24.5% at 3.00s
- **Alert Duration:** 2.50s - 8.33s (5.83 seconds)
- **Z-Score Peak:** 4.0 (extremely rare event)
- **Crowded Zones Peak:** 8 zones
- **Video Recorded:** 5 seconds of emergency footage

**Alert Outputs:**
1. Sound alert (Windows beep)
2. System notification (Toast/MessageBox)
3. Email with video attachment
4. Video file saved locally
5. Database entry for mobile access
6. Firebase sync (if available)

---

## 8. TUNING RECOMMENDATIONS

### **To Make System More Sensitive (More Alerts):**
- Decrease `Z_THRESH` (e.g., 3.0 instead of 3.5)
- Decrease `PERSISTENT_THRESH` (e.g., 0.15 instead of 0.18)
- Decrease `PERSISTENT_FRAMES` (e.g., 30 instead of 45)
- Decrease `ACCEL_THRESH` (e.g., 0.0005 instead of 0.001)
- Decrease critical zone thresholds (0.20 instead of 0.22)

### **To Make System Less Sensitive (Fewer Alerts):**
- Increase `Z_THRESH` (e.g., 4.0 instead of 3.5)
- Increase `PERSISTENT_THRESH` (e.g., 0.20 instead of 0.18)
- Increase `PERSISTENT_FRAMES` (e.g., 60 instead of 45)
- Increase `ACCEL_THRESH` (e.g., 0.002 instead of 0.001)
- Increase critical zone thresholds (0.25 instead of 0.22)

---

## 9. EXAMPLE SCENARIOS

### **Scenario 1: Sudden Rush (Spike Alert)**
- Normal density: 0.08 (8%)
- Sudden surge: 0.20 (20%)
- Z-score: 4.2 > 3.5 ✓
- Crowded zones: 5 ≥ 3 ✓
- **Result:** RED SPIKE ALERT triggered

### **Scenario 2: Gradual Build-up (Sustained Alert)**
- Density: 0.19 (19%) > 0.18 ✓
- Crowded zones: 6 ≥ 4 ✓
- Max zone: 0.28 > 0.25 ✓
- Sustained for 50 frames ✓
- **Result:** RED SUSTAINED ALERT triggered

### **Scenario 3: Exit Congestion (Critical Alert)**
- Global density: 0.12 (12%) - normal
- Center zone density: 0.24 (24%) > 0.22 ✓
- **Result:** RED CRITICAL ALERT triggered (immediate, regardless of global)

### **Scenario 4: Accelerating Crowd (Yellow Alert)**
- Density increasing: 0.10 → 0.12 → 0.15
- Acceleration: 0.0015 > 0.001 ✓
- Crowded zones: 3 ≥ 2 ✓
- **Result:** YELLOW ALERT triggered (early warning)

---

This system provides multi-layered detection to catch different types of dangerous crowd situations, from sudden rushes to gradual build-ups to critical exit congestion.
