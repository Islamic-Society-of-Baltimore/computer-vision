# Plan for Pre-Masking in streamp.py

**Objective:** Modify `streamp.py` to apply a mask derived from defined polygons to the input frame *before* sending it to the YOLO model. This aims to improve performance by reducing the data processed by the model.

**Target File:** [`streamp.py`](streamp.py)
**Target Method:** `process_stream` within the `StreamProcessor` class.

**Plan Details:**

1.  **Locate Insertion Point:**
    *   Inside the `process_stream` method.
    *   After the raw `frame` is obtained (e.g., `ret, frame = cap.read()`).
    *   Before the `frame` is passed to `self.preprocess_image(frame)` or directly converted to `frame_tensor`.

2.  **Implement Masking Logic:**
    *   Retrieve the stream-specific configuration: `stream_config = self.config['streams'].get(stream_name, {})`.
    *   Get the region definition: `region = stream_config.get('region')`.
    *   Initialize `frame_to_process = frame`.
    *   Conditionally apply mask:
        ```python
        if region and 'polygons' in region and isinstance(region['polygons'], list) and region['polygons']:
            # Create an empty (black) mask with the same height and width as the frame
            mask = np.zeros(frame.shape[:2], dtype=np.uint8)

            for poly_points in region['polygons']:
                if isinstance(poly_points, list) and len(poly_points) >= 3: # Basic validation
                    polygon_np = np.array(poly_points, dtype=np.int32)
                    cv2.fillPoly(mask, [polygon_np], 255) # Fill polygon with white

            # Apply the mask to the original frame
            frame_to_process = cv2.bitwise_and(frame, frame, mask=mask)
        # else: frame_to_process remains the original frame
        ```
    *   Ensure that `frame_to_process` is used for subsequent steps (e.g., `frame_tensor = self.preprocess_image(frame_to_process)`).

3.  **Dependencies:**
    *   Ensure `numpy` (as `np`) and `cv2` are imported in [`streamp.py`](streamp.py). (They likely already are).

4.  **No Changes to `process_results`:**
    *   The `process_results` method will receive detections based on the (potentially) masked frame. The existing logic for drawing polygon outlines in `process_results` can remain as a visual aid, showing the intended ROIs on the displayed output.

**Workflow Diagram:**
```mermaid
graph TD
    A[process_stream: Get raw frame] --> B{Polygons defined for stream?};
    B -- Yes --> C[Create black mask];
    C --> D[For each polygon, fill white on mask];
    D --> E[Apply mask to frame (bitwise_and) -> frame_to_process];
    E --> F[Preprocess frame_to_process & YOLO Inference];
    B -- No --> G[frame_to_process = original frame];
    G --> F;
    F --> H[Process Results];
```

**Testing Considerations (Post-Implementation):**
*   Visually verify that the masking is working as expected (e.g., by temporarily displaying `frame_to_process`).
*   Benchmark performance metrics (FPS, CPU/GPU usage) against the previous post-filtering implementation.
*   Test with various ROI configurations (no ROIs, single ROI, multiple ROIs, small/large ROIs).