import os
import json
import time
from web3 import Web3
from dotenv import load_dotenv

load_dotenv()

# Connect to Sepolia
w3 = Web3(Web3.HTTPProvider(os.getenv("INFURA_URL")))

if not w3.is_connected():
    raise Exception("❌ Not connected to Ethereum")

print(f"Connected to Sepolia | Block: {w3.eth.block_number}")

# Load contract
CONTRACT_ADDRESS = Web3.to_checksum_address(os.getenv("CONTRACT_ADDRESS"))
PRIVATE_KEY = os.getenv("PRIVATE_KEY")
account = w3.eth.account.from_key(PRIVATE_KEY)

# ABI (minimal)
ABI = json.loads()

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=ABI)

# State mapping
STATE_NAMES = {
    0: "CREATED",
    1: "FUNDED",
    2: "WORK_SUBMITTED",
    3: "DISPUTED",
    4: "COMPLETED",
    5: "REFUNDED"
}

# Print contract status
def print_status():
    c, f, a, amt, dl, st = contract.functions.getDetails().call()
    bal = contract.functions.getBalance().call()

    print("\n📊 --- Escrow Status ---")
    print(f"Client      : {c}")
    print(f"Freelancer  : {f}")
    print(f"Arbiter     : {a}")
    print(f"Amount      : {w3.from_wei(amt, 'ether')} ETH")
    print(f"Balance     : {w3.from_wei(bal, 'ether')} ETH")
    print(f"Deadline    : {time.ctime(dl)}")
    print(f"State       : {STATE_NAMES.get(st, st)}")
    print("--------------------------")

# Fetch events
def print_events():
    latest_block = w3.eth.block_number
    from_block = max(0, latest_block - 500)

    print(f"\n📡 Events (last 500 blocks):")

    for event_name in ["Funded", "WorkSubmitted", "DisputeResolved"]:
        event = getattr(contract.events, event_name)
        logs = event.get_logs(from_block=from_block)

        for log in logs:
            print(f"[{event_name}] Block {log.blockNumber} → {dict(log.args)}")

# Run
if __name__ == "__main__":
    print_status()
    print_events()