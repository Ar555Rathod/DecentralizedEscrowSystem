import streamlit as st
from web3 import Web3
import os
from dotenv import load_dotenv
from datetime import datetime
import json
import time

# ------------------ LOAD ENV ------------------
load_dotenv()

INFURA_URL = os.getenv("INFURA_URL")
CLIENT_KEY = os.getenv("CLIENT_PRIVATE_KEY")
FREELANCER_KEY = os.getenv("FREELANCER_PRIVATE_KEY")
ARBITER_KEY = os.getenv("ARBITER_PRIVATE_KEY")
CONTRACT_ADDRESS = Web3.to_checksum_address(os.getenv("CONTRACT_ADDRESS"))

# ------------------ WEB3 ------------------
w3 = Web3(Web3.HTTPProvider(INFURA_URL))

# ------------------ LOAD ABI ------------------
with open("abi.json") as f:
    ABI = json.load(f)

contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=ABI)

# ------------------ UI ------------------
st.set_page_config(page_title="Escrow Dashboard", layout="wide")
st.title("🔐 Escrow Dashboard")

if st.button("🔄 Refresh"):
    st.rerun()

# ------------------ ROLE SELECT ------------------
role = st.selectbox("👤 Select Role", ["Client", "Freelancer", "Arbiter"])

if role == "Client":
    PRIVATE_KEY = CLIENT_KEY
elif role == "Freelancer":
    PRIVATE_KEY = FREELANCER_KEY
else:
    PRIVATE_KEY = ARBITER_KEY

account = w3.eth.account.from_key(PRIVATE_KEY)

st.info(f"Active Role: {role}")
st.write(f"Address: {account.address}")

# ------------------ CONNECTION ------------------
if w3.is_connected():
    st.success("Connected to Sepolia")
else:
    st.error("Not connected")

# ------------------ STATE MAP ------------------
STATE_NAMES = {
    0: "CREATED",
    1: "FUNDED",
    2: "WORK SUBMITTED",
    3: "DISPUTED",
    4: "COMPLETED",
    5: "REFUNDED"
}

# ------------------ FETCH DATA ------------------
client, freelancer, arbiter, amount, deadline, state = contract.functions.getDetails().call()
balance = contract.functions.getBalance().call()

deadline_readable = datetime.fromtimestamp(deadline)

# ------------------ DISPLAY ------------------
st.subheader("📊 Escrow Overview")

col1, col2 = st.columns(2)

with col1:
    st.metric("Amount (ETH)", float(w3.from_wei(amount, 'ether')))
    st.metric("Balance (ETH)", float(w3.from_wei(balance, 'ether')))

with col2:
    st.metric("State", STATE_NAMES[state])
    st.metric("Deadline", deadline_readable.strftime("%Y-%m-%d %H:%M:%S"))

st.markdown(f"**👤 Client:** {client}")
st.markdown(f"**🧑‍💻 Freelancer:** {freelancer}")
st.markdown(f"**⚖️ Arbiter:** {arbiter}")

# ------------------ TX HELPERS ------------------
def send_tx(tx):
    signed_tx = w3.eth.account.sign_transaction(tx, PRIVATE_KEY)
    return w3.eth.send_raw_transaction(signed_tx.raw_transaction)

def base_tx():
    return {
        'from': account.address,
        'nonce': w3.eth.get_transaction_count(account.address, 'pending'),
        'gas': 500000,
        'gasPrice': w3.to_wei('20', 'gwei'),
        'chainId': 11155111
    }

# ------------------ ACTIONS ------------------
st.subheader("⚡ Actions")

fund_amount = st.number_input("Enter ETH amount", min_value=0.0)

# FUND
if st.button("💰 Fund"):
    if role != "Client":
        st.error("Only client")
    elif state != 0:
        st.error("Already funded")
    else:
        tx = contract.functions.fund().build_transaction({
            **base_tx(),
            'value': w3.to_wei(fund_amount, 'ether')
        })
        send_tx(tx)
        st.success("Funded!")
        st.rerun()

# SUBMIT
if st.button("📤 Submit Work"):
    if role != "Freelancer":
        st.error("Only freelancer")
    elif state != 1:
        st.error("Fund first")
    else:
        tx = contract.functions.submitWork().build_transaction(base_tx())
        send_tx(tx)
        st.success("Submitted!")
        st.rerun()

# APPROVE
if st.button("✅ Approve Work"):
    if role not in ["Client", "Arbiter"]:
        st.error("Only client/arbiter")
    elif state != 2:
        st.error("Submit first")
    else:
        tx = contract.functions.approveWork().build_transaction(base_tx())
        send_tx(tx)
        st.success("Approved!")
        st.rerun()

# ------------------ DISPUTE ------------------
st.subheader("⚖️ Dispute")

if st.button("🚨 Raise Dispute"):
    if state != 2:
        st.error("Submit first")
    else:
        tx = contract.functions.raiseDispute().build_transaction(base_tx())
        send_tx(tx)
        st.warning("Dispute raised")
        st.rerun()

decision = st.radio("Decision", ["Freelancer", "Client"])

if st.button("Resolve Dispute"):
    if role != "Arbiter":
        st.error("Only arbiter")
    elif state != 3:
        st.error("No dispute")
    else:
        release = decision == "Freelancer"
        tx = contract.functions.resolveDispute(release).build_transaction(base_tx())
        send_tx(tx)
        st.success("Resolved")
        st.rerun()

# ------------------ ORACLE ------------------
st.subheader("🤖 Oracle")

if st.button("Run Oracle"):
    if int(time.time()) > deadline and state not in [4, 5]:
        tx = contract.functions.refundIfExpired().build_transaction(base_tx())
        send_tx(tx)
        st.success("Refund triggered")
        st.rerun()
    else:
        st.info("No action needed")