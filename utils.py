import argparse
import sys
def parse_arguments():
    parser = argparse.ArgumentParser(description="Video Stream Processing")
    parser.add_argument('--source', type=str, required=True, choices=['youtube', 'rtsp'],
                        help="Source of the video stream: 'youtube' or 'rtsp'")
    parser.add_argument('--url', type=str, required=False, help="URL of the video stream")
    parser.add_argument('--rtsp_url', type=str, required='--source' in sys.argv and sys.argv[sys.argv.index('--source')+1] == 'rtsp', help="Full RTSP URL")    
    return parser.parse_args()

