import tkinter as tk
from config.config import Config
from models.model_manager import ModelManager
from processors.stream_processor import StreamProcessor
from processors.result_processor import ResultProcessor
from ui.control_window import ControlWindow
from utils.logger import get_logger
import sys

logger = get_logger(__name__)

def main():
    # Load configuration
    try:
        config = Config()
    except Exception as e:
        logger.error(f"Failed to load configuration: {e}")
        sys.exit(1)

    # Initialize components
    try:
        model_manager = ModelManager(config)
        result_processor = ResultProcessor(config)
        stream_processor = StreamProcessor(config, model_manager, result_processor)
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}")
        sys.exit(1)

    # Initialize UI if in debug mode
    if config.is_debug_mode():
        root = tk.Tk()
        control_window = ControlWindow(root, stream_processor.switch_model, model_manager.models)
    else:
        control_window = None

    # Start processing
    try:
        logger.info("Starting stream processing...")
        stream_processor.start()

        # Main loop
        while True:
            if control_window:
                control_window.update()
                if not control_window.root.winfo_exists():
                    break
            else:
                # If not in debug mode, you might want to add some way to gracefully exit
                # For example, checking a stop flag or handling keyboard interrupt
                pass

    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received. Shutting down...")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
    finally:
        stream_processor.stop()
        if control_window:
            control_window.root.quit()
        logger.info("Application shut down successfully")

if __name__ == "__main__":
    main()