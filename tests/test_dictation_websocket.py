"""
Test script for dictation WebSocket endpoint

This script tests the WebSocket endpoint for push-to-talk dictation.
It requires the backend server to be running.

Usage:
    python test_dictation_websocket.py
"""

import asyncio
import json
import websockets
import sys


async def test_dictation_websocket():
    """Test the dictation WebSocket endpoint"""

    uri = "ws://localhost:8000/ws/dictation"

    print("=" * 60)
    print("Dictation WebSocket Test")
    print("=" * 60)
    print(f"\nConnecting to: {uri}")

    try:
        async with websockets.connect(uri) as websocket:
            print("Connected successfully!\n")

            # Test 1: Get status
            print("Test 1: Get initial status")
            await websocket.send(json.dumps({"action": "status"}))
            response = await websocket.recv()
            data = json.loads(response)
            print(f"  Response: {json.dumps(data, indent=2)}\n")

            # Test 2: Start recording
            print("Test 2: Start recording")
            await websocket.send(json.dumps({
                "action": "start",
                "device_id": None  # Use default microphone
            }))
            response = await websocket.recv()
            data = json.loads(response)
            print(f"  Response: {json.dumps(data, indent=2)}\n")

            if data.get("type") == "error":
                print(f"ERROR: Failed to start recording - {data.get('message')}")
                return False

            # Test 3: Record for 3 seconds
            print("Test 3: Recording for 3 seconds...")
            print("  Speak into your microphone!")

            for i in range(3):
                await asyncio.sleep(1)
                print(f"  {i+1} seconds...")

            # Test 4: Get status during recording
            print("\nTest 4: Get status during recording")
            await websocket.send(json.dumps({"action": "status"}))
            response = await websocket.recv()
            data = json.loads(response)
            print(f"  Response: {json.dumps(data, indent=2)}\n")

            # Test 5: Stop recording and transcribe
            print("Test 5: Stop recording and transcribe")
            await websocket.send(json.dumps({
                "action": "stop",
                "language": None,  # Auto-detect
                "enable_ai_editing": False,
                "context": None
            }))

            # Wait for processing status
            response = await websocket.recv()
            data = json.loads(response)
            print(f"  Processing status: {json.dumps(data, indent=2)}\n")

            # Wait for transcription result
            response = await websocket.recv()
            data = json.loads(response)
            print(f"  Transcription result: {json.dumps(data, indent=2)}\n")

            if data.get("type") == "result":
                print(f"SUCCESS: Transcribed text: '{data.get('text')}'")
                print(f"  Language: {data.get('language')}")
                print(f"  Confidence: {data.get('confidence'):.2f}")
                print(f"  Processing time: {data.get('processing_time_ms')}ms")
            else:
                print(f"ERROR: Expected result, got {data.get('type')}")
                return False

            # Test 6: Test cancel
            print("\n\nTest 6: Start and cancel recording")
            await websocket.send(json.dumps({
                "action": "start",
                "device_id": None
            }))
            response = await websocket.recv()
            data = json.loads(response)
            print(f"  Started: {json.dumps(data, indent=2)}\n")

            await asyncio.sleep(1)

            await websocket.send(json.dumps({"action": "cancel"}))
            response = await websocket.recv()
            data = json.loads(response)
            print(f"  Cancelled: {json.dumps(data, indent=2)}\n")

            print("\n" + "=" * 60)
            print("All tests passed!")
            print("=" * 60)

            return True

    except websockets.exceptions.WebSocketException as e:
        print(f"\nERROR: WebSocket error - {e}")
        print("\nMake sure the backend server is running:")
        print("  cd backend && python main.py")
        return False

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_microphone_listing():
    """Test the microphone listing endpoint"""

    import aiohttp

    url = "http://localhost:8000/dictation/microphones"

    print("=" * 60)
    print("Microphone Listing Test")
    print("=" * 60)
    print(f"\nTesting endpoint: {url}\n")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    print("Available microphones:")
                    print(json.dumps(data, indent=2))
                    print("\nTest passed!")
                    return True
                else:
                    print(f"ERROR: Got status code {response.status}")
                    return False

    except Exception as e:
        print(f"ERROR: {e}")
        print("\nMake sure the backend server is running:")
        print("  cd backend && python main.py")
        return False


async def main():
    """Run all tests"""

    # Test microphone listing endpoint
    result1 = await test_microphone_listing()

    print("\n\n")

    # Test WebSocket
    result2 = await test_dictation_websocket()

    if result1 and result2:
        print("\n\nAll tests completed successfully!")
        return 0
    else:
        print("\n\nSome tests failed!")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        sys.exit(1)
