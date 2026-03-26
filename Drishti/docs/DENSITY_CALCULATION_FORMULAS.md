# Mathematical Formulas for Crowd Density Detection

## 1. Core Density Calculation

### 1.1 Foreground Detection (Background Subtraction)
```
MOG2 Model: Gaussian Mixture Model with adaptive learning
Parameters:
  - history = 500 frames
  - varThreshold = 36
  - detectShadows = True

Foreground Mask:
  fgmask = MOG2.apply(frame)
  fgmask_cleaned = medianBlur(fgmask, kernel_size=5)
```

### 1.2 Global Density Formula
```
D(t) = (Σ foreground_pixels) / (Total_ROI_pixels)

Where:
  D(t) = Density at time t (normalized 0-1)
  foreground_pixels = pixels where fgmask > 127
  Total_ROI_pixels = width × height of ROI

Code equivalent:
  density = np.count_nonzero(fgmask > 127) / (w * h)
```

**Mathematical Notation:**
```
D(t) = |{p ∈ ROI : fgmask(p) > 127}| / |ROI|
```

---

## 2. Zone-Based Density Analysis

### 2.1 Frame Segmentation
```
Zone Dimensions:
  zone_size = 100 pixels
  zones_x = floor(width / zone_size)
  zones_y = floor(height / zone_size)
  total_zones = zones_x × zones_y
```

### 2.2 Individual Zone Density
```
For zone (i, j) at position (row=i, col=j):

  y1 = i × zone_size
  y2 = min((i + 1) × zone_size, height)
  x1 = j × zone_size
  x2 = min((j + 1) × zone_size, width)

  zone_mask = fgmask[y1:y2, x1:x2]
  D_zone(i,j) = |{p ∈ zone : zone_mask(p) > 127}| / |zone|

Where:
  D_zone(i,j) = Density of zone at position (i,j)
  |zone| = (x2 - x1) × (y2 - y1)
```

### 2.3 Critical Zone (Center/Exit) Density
```
Critical Zone Selection:
  IF zones_y ≥ 3 AND zones_x ≥ 3:
    critical_idx = 1 × zones_x + 1  (center 3×3 grid)
  ELSE IF zones_y > 1 AND zones_x > 1:
    critical_idx = floor(zones_y/2) × zones_x + floor(zones_x/2)
  ELSE:
    critical_idx = 0  (single zone)

Critical Density:
  D_critical(t) = mean([D_zone(i) for i in critical_zones])
```

### 2.4 Distribution Metrics
```
Average Zone Density:
  D_avg_zones(t) = (1/N) × Σ D_zone(i)  for all zones i

Maximum Zone Density:
  D_max_zone(t) = max(D_zone(i))  for all zones i

Crowded Zones Count:
  N_crowded(t) = |{i : D_zone(i) > 0.15}|
```

---

## 3. Rolling Statistics for Trend Analysis

### 3.1 Rolling Window
```
Rolling Window Size: R_MEAN = 60 frames

Rolling Density History:
  D_rolling = [D(t-R_MEAN+1), D(t-R_MEAN+2), ..., D(t)]
```

### 3.2 Statistical Measures
```
Rolling Mean:
  μ(t) = (1/R_MEAN) × Σ D(i)  for i ∈ [t-R_MEAN+1, t]

Rolling Standard Deviation:
  σ(t) = sqrt((1/R_MEAN) × Σ (D(i) - μ(t))²)

Rolling Variance:
  σ²(t) = (1/R_MEAN) × Σ (D(i) - μ(t))²
```

---

## 4. Z-Score for Spike Detection

### 4.1 Z-Score Formula
```
Z(t) = (D(t) - μ(t)) / σ(t)

Where:
  Z(t) = Z-score at time t
  D(t) = Current density
  μ(t) = Rolling mean of last R_MEAN frames
  σ(t) = Rolling standard deviation

Spike Alert Condition:
  spike_alert = True  IF:
    Z(t) > Z_THRESH (3.5) AND N_crowded(t) ≥ 3
```

**Interpretation:**
- Z > 3.5 means current density is 3.5 standard deviations above the rolling mean
- Indicates an unusual spike in crowd density

---

## 5. Acceleration (Rate of Change)

### 5.1 First Derivative (Velocity)
```
Velocity Window:
  window_size = ACCEL_WINDOW = 15 frames

Previous Window Velocities:
  v1(i) = D(i+1) - D(i)  for i ∈ [t-ACCEL_WINDOW-1, t-2]

Current Window Velocities:
  v2(i) = D(i+1) - D(i)  for i ∈ [t-ACCEL_WINDOW, t-1]

Mean Velocities:
  v̄_prev = (1/ACCEL_WINDOW) × Σ v1(i)
  v̄_curr = (1/ACCEL_WINDOW) × Σ v2(i)
```

### 5.2 Second Derivative (Acceleration)
```
Acceleration Formula:
  a(t) = v̄_curr - v̄_prev
       = mean(v2) - mean(v1)
       = mean([D(i+1) - D(i) for i ∈ [t-ACCEL_WINDOW, t-1]])
         - mean([D(i+1) - D(i) for i ∈ [t-ACCEL_WINDOW-1, t-2]])

Mathematical Form:
  a(t) = (1/W) × Σ [D(t-W+i) - D(t-W+i-1)] 
         - (1/W) × Σ [D(t-W+i-1) - D(t-W+i-2)]

Where W = ACCEL_WINDOW = 15
```

### 5.3 Critical Zone Acceleration
```
Critical Zone Acceleration:
  a_critical(t) = mean(diff(D_critical[curr_window])) 
                   - mean(diff(D_critical[prev_window]))

Where:
  curr_window = D_critical[t-ACCEL_WINDOW : t]
  prev_window = D_critical[t-ACCEL_WINDOW-2 : t-2]
```

---

## 6. Alert Detection Formulas

### 6.1 Red Alert Conditions

#### 6.1.1 Spike Alert
```
RED ALERT (Spike):
  IF Z(t) > 3.5 AND N_crowded(t) ≥ 3:
    RED ALERT triggered
```

#### 6.1.2 Sustained Congestion Alert
```
RED ALERT (Sustained):
  IF D(t) > PERSISTENT_THRESH (0.18) 
     AND N_crowded(t) ≥ 4 
     AND D_max_zone(t) > 0.25:
    
    persistent_counter += 1
  
  IF persistent_counter ≥ PERSISTENT_FRAMES (45):
    RED ALERT triggered
```

#### 6.1.3 Critical Zone Alert
```
RED ALERT (Critical Zone):
  IF D_critical(t) > 0.22:
    CRITICAL RED ALERT triggered
```

### 6.2 Yellow Alert (Early Warning)

#### 6.2.1 Acceleration-Based Warning
```
YELLOW ALERT (Acceleration):
  IF a(t) > ACCEL_THRESH (0.001) 
     AND N_crowded(t) ≥ 2:
    YELLOW ALERT triggered
```

#### 6.2.2 Critical Zone Acceleration Warning
```
YELLOW ALERT (Critical Zone):
  IF a_critical(t) > 0.01 
     AND D_critical(t) > 0.13:
    CRITICAL YELLOW ALERT triggered
```

---

## 7. Accuracy Detection Methods

### 7.1 Ground Truth Metrics

#### 7.1.1 Manual Annotation
```
Accuracy Metrics:
  True Positive (TP) = Alert triggered AND actual emergency exists
  False Positive (FP) = Alert triggered BUT no emergency exists
  True Negative (TN) = No alert AND no emergency exists
  False Negative (FN) = No alert BUT emergency exists

Precision = TP / (TP + FP)
Recall = TP / (TP + FN)
F1-Score = 2 × (Precision × Recall) / (Precision + Recall)
Accuracy = (TP + TN) / (TP + TN + FP + FN)
```

#### 7.1.2 Confusion Matrix
```
                    Predicted
                Alert    No Alert
Actual Alert    TP       FN
No Alert        FP       TN
```

### 7.2 Density Accuracy Validation

#### 7.2.1 Manual Count Comparison
```
Density Accuracy:
  D_actual = (Manual_person_count) / (ROI_area × persons_per_pixel_estimate)
  D_detected = Calculated density from algorithm
  
  Density Error = |D_actual - D_detected|
  Density Accuracy = 1 - (Density Error / D_actual)
  
  Relative Error = |D_actual - D_detected| / D_actual × 100%
```

#### 7.2.2 Intersection over Union (IoU) for Foreground
```
Foreground Detection Accuracy:
  IoU = |Foreground_ground_truth ∩ Foreground_detected| 
        / |Foreground_ground_truth ∪ Foreground_detected|
  
  Where:
    Foreground_ground_truth = Manually annotated foreground pixels
    Foreground_detected = Pixels where fgmask > 127
```

### 7.3 Temporal Accuracy

#### 7.3.1 Alert Timing Accuracy
```
Timing Metrics:
  Detection Delay = t_alert_triggered - t_actual_event_start
  
  Early Detection Rate = |{alerts: detection_delay < 0}| / total_alerts
  Late Detection Rate = |{alerts: detection_delay > threshold}| / total_alerts
```

### 7.4 Statistical Validation

#### 7.4.1 Density Distribution Analysis
```
Density Statistics Validation:
  Expected Mean (μ_expected) = Average density from manual counting
  Detected Mean (μ_detected) = Mean of all detected densities
  
  Mean Absolute Error (MAE):
    MAE = (1/n) × Σ |D_actual(t) - D_detected(t)|
  
  Root Mean Square Error (RMSE):
    RMSE = sqrt((1/n) × Σ (D_actual(t) - D_detected(t))²)
  
  Coefficient of Determination (R²):
    R² = 1 - (Σ(D_actual(t) - D_detected(t))²) 
             / (Σ(D_actual(t) - mean(D_actual))²)
```

#### 7.4.2 Threshold Sensitivity Analysis
```
Sensitivity Metrics:
  True Positive Rate (TPR) = TP / (TP + FN) = Recall
  False Positive Rate (FPR) = FP / (FP + TN)
  
  ROC Curve: Plot TPR vs FPR for different threshold values
  AUC (Area Under Curve) = Integral of ROC curve
```

### 7.5 Zone-Based Accuracy

#### 7.5.1 Zone Density Accuracy
```
For each zone (i,j):
  Zone_Accuracy(i,j) = 1 - |D_zone_actual(i,j) - D_zone_detected(i,j)|
  
Overall Zone Accuracy:
  Mean_Zone_Accuracy = (1/N) × Σ Zone_Accuracy(i,j)
```

### 7.6 Implementation for Accuracy Testing

```python
# Pseudo-code for accuracy validation

def calculate_density_accuracy(ground_truth_video, detected_densities):
    """
    Calculate accuracy metrics for density detection
    """
    # 1. Load ground truth (manual annotations)
    gt_densities = load_ground_truth(ground_truth_video)
    
    # 2. Calculate errors
    errors = [abs(gt - det) for gt, det in zip(gt_densities, detected_densities)]
    
    # 3. Calculate metrics
    mae = np.mean(errors)
    rmse = np.sqrt(np.mean([e**2 for e in errors]))
    r_squared = calculate_r_squared(gt_densities, detected_densities)
    
    return {
        'MAE': mae,
        'RMSE': rmse,
        'R²': r_squared,
        'Mean_Error': np.mean(errors),
        'Std_Error': np.std(errors)
    }

def calculate_alert_accuracy(ground_truth_alerts, detected_alerts):
    """
    Calculate precision, recall, F1-score for alert detection
    """
    # Match alerts within time windows
    tp, fp, fn = 0, 0, 0
    
    for gt_alert in ground_truth_alerts:
        matched = False
        for det_alert in detected_alerts:
            if abs(det_alert.time - gt_alert.time) < threshold:
                tp += 1
                matched = True
                break
        if not matched:
            fn += 1
    
    for det_alert in detected_alerts:
        matched = False
        for gt_alert in ground_truth_alerts:
            if abs(det_alert.time - gt_alert.time) < threshold:
                matched = True
                break
        if not matched:
            fp += 1
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    
    return {
        'Precision': precision,
        'Recall': recall,
        'F1-Score': f1,
        'TP': tp,
        'FP': fp,
        'FN': fn
    }
```

---

## 8. Key Parameters and Their Impact

| Parameter | Value | Purpose | Impact on Accuracy |
|-----------|-------|---------|-------------------|
| R_MEAN | 60 | Rolling window size | Larger = smoother trends, less sensitive to noise |
| Z_THRESH | 3.5 | Spike detection threshold | Higher = fewer false positives, may miss small spikes |
| PERSISTENT_THRESH | 0.18 | Sustained density threshold | Higher = only very crowded scenes trigger |
| PERSISTENT_FRAMES | 45 | Frames needed for sustained alert | More frames = fewer false positives |
| ACCEL_WINDOW | 15 | Acceleration calculation window | Larger = smoother acceleration, less noise |
| ACCEL_THRESH | 0.001 | Acceleration threshold | Lower = more sensitive to rapid increases |
| zone_size | 100 | Zone pixel size | Smaller = finer granularity, more computation |

---

## 9. Recommendations for Accuracy Improvement

1. **Calibration with Ground Truth:**
   - Manually annotate test videos with actual person counts
   - Adjust thresholds based on precision-recall curves

2. **Multi-scale Detection:**
   - Use multiple zone sizes to detect both local and global patterns
   - Combine results with weighted voting

3. **Temporal Filtering:**
   - Apply Kalman filter to density estimates
   - Reduce noise while maintaining responsiveness

4. **Scene-Specific Adaptation:**
   - Learn optimal thresholds per camera location
   - Adapt to lighting conditions and camera angles

5. **Validation Metrics to Track:**
   - Daily/weekly precision, recall, F1-score
   - False positive rate trends
   - Average detection delay

