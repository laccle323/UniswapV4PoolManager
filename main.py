from web3 import Web3
import json
import time

provider_url = "https://unichain-rpc.publicnode.com"
w3 = Web3(Web3.HTTPProvider(provider_url))

PRIVATE_KEY = "Your Private Key"
ACCOUNT = w3.eth.account.from_key(PRIVATE_KEY).address

POOL_MANAGER_ADDRESS = Web3.to_checksum_address("0x1F98400000000000000000000000000000000004")
QUOTER_ADDRESS = Web3.to_checksum_address("0x333E3C607B141b18fF6de9f258db6e77fE7491E0")

with open("UniswapV4PoolManager.json") as f:
    POOL_MANAGER_ABI = json.load(f)
with open("UniswapV4Quoter.json") as f:
    QUOTER_ABI = json.load(f)

pool_manager = w3.eth.contract(address=POOL_MANAGER_ADDRESS, abi=POOL_MANAGER_ABI)
quoter = w3.eth.contract(address=QUOTER_ADDRESS, abi=QUOTER_ABI)

def get_price(token_in, token_out, fee, amount_in=10**18):
    quote_params = (
        (Web3.to_checksum_address(token_in), Web3.to_checksum_address(token_out), fee, 10, Web3.to_checksum_address("0x0000000000000000000000000000000000000000")),  # struct
        True,
        amount_in,
        b''
    )

    quoted = quoter.functions.quoteExactInputSingle(quote_params).call()
    amount_out, gas_estimate = quoted
    return amount_out / amount_in, gas_estimate

def market_order(token_in, token_out, fee, amount_in):
    token0, token1 = sorted(
        [Web3.to_checksum_address(token_in), Web3.to_checksum_address(token_out)]
    )
    pool_key = (
        token0,
        token1,
        fee,
        10,
        "0x0000000000000000000000000000000000000000"
    )

    zeroForOne = (token_in.lower() == token0.lower())
    swap_params = (
        zeroForOne,
        -int(amount_in),
        0
    )

    tx = pool_manager.functions.swap(
        pool_key,
        swap_params,
        b''
    ).build_transaction({
        "from": ACCOUNT,
        "nonce": w3.eth.get_transaction_count(ACCOUNT),
        "gas": 500_000,
        "gasPrice": w3.eth.gas_price,
    })

    signed_tx = w3.eth.account.sign_transaction(tx, private_key=PRIVATE_KEY)
    tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
    return w3.eth.wait_for_transaction_receipt(tx_hash)

def limit_order(token_in, token_out, fee, amount_in, target_price, check_interval=10):
    while True:
        price, _ = get_price(token_in, token_out, fee, amount_in)
        if price >= target_price:
            return market_order(token_in, token_out, fee, amount_in)
        time.sleep(check_interval)

if __name__ == "__main__":
    token0  = "0x9151434b16b9763660705744891fA906F660EcC5"
    token1 = "0x927B51f251480a681271180DA4de28D44EC4AfB8"
    amount = 10**18

    market_order(token0, token1, 500, amount)
    limit_order(token0, token1, 500, amount, target_price=1.05)
