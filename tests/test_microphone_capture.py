"""
Test script for microphone capture functionality

This script tests the microphone capture module and verifies that
audio can be recorded from the default microphone.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from core.microphone_capture import MicrophoneCapture


def test_list_microphones():
    """Test listing available microphones"""
    print("=== Test: List Microphones ===\n")

    capture = MicrophoneCapture()
    microphones = capture.list_microphones()

    if not microphones:
        print("WARNING: No microphones found!")
        return False

    print(f"Found {len(microphones)} microphone(s):\n")
    for mic in microphones:
        default_marker = " [DEFAULT]" if mic['is_default'] else ""
        print(f"  ID: {mic['id']}{default_marker}")
        print(f"  Name: {mic['name']}")
        print(f"  Channels: {mic['channels']}")
        print(f"  Sample Rate: {mic['samplerate']} Hz")
        print()

    return True


def test_get_default_microphone():
    """Test getting default microphone"""
    print("\n=== Test: Get Default Microphone ===\n")

    capture = MicrophoneCapture()
    default_mic = capture.get_default_microphone()

    if default_mic:
        print(f"Default microphone: {default_mic['name']}")
        print(f"  ID: {default_mic['id']}")
        print(f"  Channels: {default_mic['channels']}")
        print(f"  Sample Rate: {default_mic['samplerate']} Hz")
        return True
    else:
        print("WARNING: No default microphone found!")
        return False


def test_microphone_recording():
    """Test recording from microphone"""
    print("\n=== Test: Microphone Recording ===\n")

    import time

    capture = MicrophoneCapture()

    print("Starting 3-second test recording...")
    print("Speak into your microphone!")

    try:
        capture.start_recording()
        print("Recording started...")

        # Record for 3 seconds
        for i in range(3):
            time.sleep(1)
            duration = capture.get_recording_duration()
            print(f"  {i+1}s - Duration: {duration:.2f}s")

        # Stop recording
        audio_bytes = capture.stop_recording()

        print(f"\nRecording complete!")
        print(f"  Audio size: {len(audio_bytes)} bytes")
        print(f"  Format: WAV (16kHz mono)")

        # Save to file for verification
        test_file = "test_recording.wav"
        with open(test_file, "wb") as f:
            f.write(audio_bytes)

        print(f"  Saved to: {test_file}")
        print("\nYou can play this file to verify the recording worked.")

        return True

    except Exception as e:
        print(f"ERROR: Recording failed - {e}")
        return False


def test_cancel_recording():
    """Test canceling a recording"""
    print("\n=== Test: Cancel Recording ===\n")

    import time

    capture = MicrophoneCapture()

    try:
        capture.start_recording()
        print("Recording started...")

        time.sleep(1)
        print("Canceling recording...")

        capture.cancel_recording()
        print("Recording canceled successfully!")

        return True

    except Exception as e:
        print(f"ERROR: Cancel failed - {e}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("Microphone Capture Test Suite")
    print("=" * 60)

    results = []

    # Test 1: List microphones
    results.append(("List Microphones", test_list_microphones()))

    # Test 2: Get default microphone
    results.append(("Get Default Microphone", test_get_default_microphone()))

    # Test 3: Record audio
    results.append(("Record Audio", test_microphone_recording()))

    # Test 4: Cancel recording
    results.append(("Cancel Recording", test_cancel_recording()))

    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  {test_name}: {status}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\nAll tests passed!")
        return 0
    else:
        print(f"\n{total - passed} test(s) failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
