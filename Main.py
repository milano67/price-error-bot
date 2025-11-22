# main.py

import discord
from discord.ext import commands, tasks
import aiohttp
from bs4 import BeautifulSoup

# -----------------------------
# CONFIGURATION
# -----------------------------
BOT_TOKEN = os . getenv("BOT_TOKEN”) # 
CHECK_INTERVAL = 120  # seconds between scans
MIN_DISCOUNT = 0.8  # 80%
MAX_DISCOUNT = 1.0  # 100%

CHANNEL_ID = 1441611828999356527  # Your Discord channel for all deals

# -----------------------------
# BOT SETUP
# -----------------------------
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# -----------------------------
# HELPER FUNCTION
# -----------------------------
async def fetch_html(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            return await response.text()

def calculate_discount(original, current):
    if original == 0:
        return 0
    return 1 - (current / original)
# -----------------------------
# AMAZON SCRAPER
# -----------------------------
async def check_amazon():
    url = "https://www.amazon.ca/s?k=gaming+mouse"
    html = await fetch_html(url)
    soup = BeautifulSoup(html, "lxml")
    product = soup.find("div", {"data-component-type": "s-search-result"})
    if product:
        title_tag = product.find("h2")
        price_tag = product.find("span", {"class": "a-price-whole"})
        orig_price_tag = product.find("span", {"class": "a-price a-text-price"})
        if title_tag and price_tag:
            title = title_tag.text.strip()
            price = float(price_tag.text.replace(",", ""))
            orig_price = float(orig_price_tag.text.replace("$","").replace(",", "")) if orig_price_tag else price*5  # estimate original if not found
            discount = calculate_discount(orig_price, price)
            if MIN_DISCOUNT <= discount <= MAX_DISCOUNT:
                return f"Amazon deal: **{title}** - ${price} ({int(discount*100)}% off)"
    return None

# -----------------------------
# WALMART SCRAPER
# -----------------------------
async def check_walmart():
    url = "https://www.walmart.ca/search?q=gaming+mouse"
    html = await fetch_html(url)
    soup = BeautifulSoup(html, "lxml")
    product = soup.find("div", {"class": "search-result-gridview-item-wrapper"})
    if product:
        title_tag = product.find("a", {"class": "product-title-link"})
        price_tag = product.find("span", {"class": "price-characteristic"})
        orig_price_tag = product.find("span", {"class": "price-mantissa"})
        if title_tag and price_tag:
            title = title_tag.text.strip()
            price = float(price_tag.text)
            orig_price = float(orig_price_tag.text) if orig_price_tag else price*5
            discount = calculate_discount(orig_price, price)
            if MIN_DISCOUNT <= discount <= MAX_DISCOUNT:
                return f"Walmart deal: **{title}** - ${price} ({int(discount*100)}% off)"
    return None

# -----------------------------
# BESTBUY SCRAPER
# -----------------------------
async def check_bestbuy():
    url = "https://www.bestbuy.ca/en-ca/category/mice-keyboards/20366"
    html = await fetch_html(url)
    soup = BeautifulSoup(html, "lxml")
    product = soup.find("li", {"class": "product-item"})
    if product:
        title_tag = product.find("h4")
        price_tag = product.find("div", {"class": "priceView-hero-price priceView-customer-price"})
        if title_tag and price_tag:
            title = title_tag.text.strip()
            price_text = price_tag.find("span")
            price = float(price_text.text.replace("$","").replace(",", "")) if price_text else 0
            orig_price = price*5  # estimate if not found
            discount = calculate_discount(orig_price, price)
            if MIN_DISCOUNT <= discount <= MAX_DISCOUNT:
                return f"BestBuy deal: **{title}** - ${price} ({int(discount*100)}% off)"
    return None

# -----------------------------
# PRICE SCANNING LOOP
# -----------------------------
@tasks.loop(seconds=CHECK_INTERVAL)
async def scan_prices():
    for func in [check_amazon, check_walmart, check_bestbuy]:
        message = await func()
        if message:
            channel = bot.get_channel(CHANNEL_ID)
            if channel:
                await channel.send(message)

# -----------------------------
# BOT EVENTS
# -----------------------------
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    scan_prices.start()

@bot.command()
async def ping(ctx):
    await ctx.send("Pong! Bot is online.")
