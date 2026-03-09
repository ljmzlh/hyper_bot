import os
import time
from dotenv import load_dotenv
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info
from hyperliquid.utils import constants
from eth_account import Account

# 1. 加载 .env 配置
load_dotenv()

def mainnet_test():
    print("🚀 启动 Hyperliquid 主网连接测试...")
    
    # 2. 读取私钥和地址
    secret_key = os.getenv("SECRET_KEY")
    user_address = os.getenv("ACCOUNT_ADDRESS")
    
    # 简单的检查
    if not secret_key:
        print("❌ 错误: .env 文件里没找到 SECRET_KEY")
        return
    if not user_address:
        print("❌ 错误: .env 文件里没找到 ACCOUNT_ADDRESS")
        return

    try:
        # 3. 初始化账户 (Account) 和 API (Exchange/Info)
        # 这里的 Account 是用来签名的 API Wallet
        account = Account.from_key(secret_key)
        print(f"🔑 API 钱包 (签名方): {account.address}")
        print(f"🏦 主账户 (资金方): {user_address}")

        # 连接主网
        info = Info(constants.MAINNET_API_URL, skip_ws=True)
        exchange = Exchange(account, constants.MAINNET_API_URL, account_address=user_address)

        # 4. 查余额
        print("正在检查余额...")
        user_state = info.user_state(user_address)
        margin_summary = user_state["marginSummary"]
        account_value = float(margin_summary["accountValue"])
        print(f"💰 账户净值: ${account_value:.2f} USDC")

        if account_value < 5:
            print("⚠️ 余额太少，可能不够支付最小下单金额 (约 $10)")

        # 5. 获取 BTC 价格
        print("正在获取 BTC 价格...")
        all_mids = info.all_mids()
        btc_price = float(all_mids["BTC"])
        print(f"📊 BTC 当前市价: ${btc_price:,.2f}")

        # 6. 计算一个最小仓位
        # Hyperliquid 最小名义价值约 10 USD，我们用 12 USD 安全一点
        min_notional = 12
        sz = round(min_notional / btc_price, 5)
        
        # 7. 挂一个【安全】的测试单
        # 价格设为当前价 + 10%，做空。这样绝对不会马上成交。
        limit_px = int(btc_price * 1.1)
        print(f"🛡️ 准备在 ${limit_px} 挂一个测试空单 ({sz} BTC)...")

        order_result = exchange.order(
            name="BTC",
            is_buy=False,  # False = 卖出/做空
            sz=sz,
            limit_px=limit_px,
            order_type={"limit": {"tif": "Gtc"}}, # Gtc = Good Till Cancelled
            reduce_only=False
        )
        
        # 8. 检查结果
        status = order_result["status"]
        if status == "ok":
            print("✅ 挂单成功！API 权限正常。")
            
            # 9. 自动撤单
            print("⏳ 3秒后自动撤单...")
            time.sleep(3)
            
            # 取消刚才挂的单
            print("🧹 正在撤单清理...")
            
            # 查一下当前的挂单
            open_orders = info.open_orders(user_address)
            btc_orders = [o for o in open_orders if o['coin'] == 'BTC']
            
            if btc_orders:
                for o in btc_orders:
                    exchange.cancel("BTC", o['oid'])
                print(f"✅ 已撤销 {len(btc_orders)} 个测试挂单。测试结束！")
            else:
                print("❓ 奇怪，没找到挂单，可能已经被取消了。")
                
        else:
            print(f"❌ 挂单失败: {order_result}")

    except Exception as e:
        print(f"❌ 发生错误: {e}")
        print("💡 提示: 检查 .env 里的私钥是否正确，是不是填反了？")

if __name__ == "__main__":
    mainnet_test()