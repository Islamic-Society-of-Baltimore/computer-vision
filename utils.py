import argparse
import sys
import cv2

def parse_arguments():
    parser = argparse.ArgumentParser(description='Object Detection')
    parser.add_argument('--rtsp_url', type=str, help='RTSP URL of the video stream')
    parser.add_argument('--youtube_url', type=str, help='YouTube URL of the video stream')
    parser.add_argument('--disable_bigquery', action='store_true', help='Disable data streaming to BigQuery')
    parser.add_argument('--disable_twilio', action='store_true', help='Disable Twilio SMS alerts')
    parser.add_argument('--people_threshold', type=int, default=20, help='Threshold for sending SMS alert')
    args = parser.parse_args()
    
    if not args.rtsp_url and not args.youtube_url:
        parser.error("Either --rtsp_url or --youtube_url must be provided")
    if args.rtsp_url and args.youtube_url:
        parser.error("Please provide either --rtsp_url or --youtube_url, not both")
    
    return args

def resize_frame(frame, max_width=1280, max_height=720):
    height, width = frame.shape[:2]
    if width > max_width or height > max_height:
        scale = min(max_width / width, max_height / height)
        new_width = int(width * scale)
        new_height = int(height * scale)
        return cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)
    return frame
