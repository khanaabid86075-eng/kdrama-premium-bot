#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
KdramaEditStudio Premium Link Bot
"""

import logging
import sqlite3
import random
import string
import io
import qrcode
from datetime import datetime
from typing import Dict, List, Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler
)

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============ CONFIGURATION ============
# ⚠️ IMPORTANT: @BotFather se naya token lo
BOT_TOKEN = "8772834948:AAHbiMtFM9f-W11r4R8N7KypiPE2l2nlPpA"  # <--- YAHAN NEW TOKEN DAALO

# ⚠️ IMPORTANT: @userinfobot se apni REAL USER ID lo
ADMIN_ID = 5438390852  # <--- APNI REAL USER ID DAALO

# Bot Configuration
BOT_USERNAME = "Kddramapaidbot"  # <--- FIXED
BOT_NAME = "Kddramapaidbot"
ADMIN_USERNAME = "@Itz_me_016"  # <--- UPDATED

# Payment Configuration
UPI_ID = "8287044654-3@ybl"
UPI_NAME = "KdramaEditStudio"

# Channel Configuration
CHANNEL_LINK = "https://t.me/+jJf9FzrDuJ5mMDhl"
CHANNEL_USERNAME = "@kdramaeditstudio"

DB_PATH = "bot_database.db"

# Conversation states
WAITING_THUMBNAIL, WAITING_CAPTION, WAITING_LINK, WAITING_PRICE = range(4)
WAITING_BROADCAST = 4
WAITING_CHANGE_PRICE = 5

class Database:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self.init_db()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)
    
    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                joined_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dramas (
                drama_id TEXT PRIMARY KEY,
                thumbnail_file_id TEXT,
                caption TEXT,
                original_link TEXT,
                price REAL,
                added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                payment_id TEXT PRIMARY KEY,
                user_id INTEGER,
                drama_id TEXT,
                amount REAL,
                payment_screenshot_id TEXT,
                status TEXT DEFAULT 'pending',
                request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                approved_date TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                user_id INTEGER,
                drama_id TEXT,
                payment_id TEXT,
                delivered_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("✅ Database initialized!")
    
    def add_user(self, user_id: int, username: str = None, first_name: str = None):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO users (user_id, username, first_name, is_active)
            VALUES (?, ?, ?, 1)
        ''', (user_id, username, first_name))
        conn.commit()
        conn.close()
    
    def add_drama(self, drama_id: str, thumbnail_file_id: str, caption: str, 
                  original_link: str, price: float) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO dramas (drama_id, thumbnail_file_id, caption, original_link, price)
                VALUES (?, ?, ?, ?, ?)
            ''', (drama_id, thumbnail_file_id, caption, original_link, price))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error adding drama: {e}")
            return False
    
    def get_drama(self, drama_id: str) -> Optional[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM dramas WHERE drama_id = ? AND is_active = 1', (drama_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                'drama_id': row[0],
                'thumbnail_file_id': row[1],
                'caption': row[2],
                'original_link': row[3],
                'price': row[4],
                'added_date': row[5],
                'is_active': row[6]
            }
        return None
    
    def get_all_dramas(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM dramas WHERE is_active = 1 ORDER BY added_date DESC')
        rows = cursor.fetchall()
        conn.close()
        dramas = []
        for row in rows:
            dramas.append({
                'drama_id': row[0],
                'thumbnail_file_id': row[1],
                'caption': row[2],
                'original_link': row[3],
                'price': row[4],
                'added_date': row[5],
                'is_active': row[6]
            })
        return dramas
    
    def update_drama(self, drama_id: str, **kwargs) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            for key, value in kwargs.items():
                cursor.execute(f'UPDATE dramas SET {key} = ? WHERE drama_id = ?', (value, drama_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error updating drama: {e}")
            return False
    
    def delete_drama(self, drama_id: str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DELETE FROM dramas WHERE drama_id = ?', (drama_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error deleting drama: {e}")
            return False
    
    def add_payment(self, payment_id: str, user_id: int, drama_id: str, 
                   amount: float, screenshot_id: str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO payments (payment_id, user_id, drama_id, amount, payment_screenshot_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (payment_id, user_id, drama_id, amount, screenshot_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error adding payment: {e}")
            return False
    
    def approve_payment(self, payment_id: str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE payments SET status = 'approved', approved_date = CURRENT_TIMESTAMP
                WHERE payment_id = ?
            ''', (payment_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error approving payment: {e}")
            return False
    
    def reject_payment(self, payment_id: str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('UPDATE payments SET status = "rejected" WHERE payment_id = ?', (payment_id,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error rejecting payment: {e}")
            return False
    
    def get_payment(self, payment_id: str) -> Optional[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM payments WHERE payment_id = ?', (payment_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                'payment_id': row[0],
                'user_id': row[1],
                'drama_id': row[2],
                'amount': row[3],
                'payment_screenshot_id': row[4],
                'status': row[5],
                'request_date': row[6],
                'approved_date': row[7]
            }
        return None
    
    def get_pending_payments(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM payments WHERE status = "pending" ORDER BY request_date DESC')
        rows = cursor.fetchall()
        conn.close()
        payments = []
        for row in rows:
            payments.append({
                'payment_id': row[0],
                'user_id': row[1],
                'drama_id': row[2],
                'amount': row[3],
                'payment_screenshot_id': row[4],
                'status': row[5],
                'request_date': row[6],
                'approved_date': row[7]
            })
        return payments
    
    def add_order(self, order_id: str, user_id: int, drama_id: str, payment_id: str) -> bool:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO orders (order_id, user_id, drama_id, payment_id)
                VALUES (?, ?, ?, ?)
            ''', (order_id, user_id, drama_id, payment_id))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logger.error(f"Error adding order: {e}")
            return False
    
    def get_user_orders(self, user_id: int) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT o.*, d.caption, d.original_link 
            FROM orders o
            JOIN dramas d ON o.drama_id = d.drama_id
            WHERE o.user_id = ?
            ORDER BY o.delivered_date DESC
        ''', (user_id,))
        rows = cursor.fetchall()
        conn.close()
        orders = []
        for row in rows:
            orders.append({
                'order_id': row[0],
                'user_id': row[1],
                'drama_id': row[2],
                'payment_id': row[3],
                'delivered_date': row[4],
                'caption': row[5],
                'original_link': row[6]
            })
        return orders
    
    def get_statistics(self) -> Dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1')
        total_users = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM dramas WHERE is_active = 1')
        total_dramas = cursor.fetchone()[0]
        cursor.execute('SELECT COUNT(*) FROM orders')
        total_orders = cursor.fetchone()[0]
        cursor.execute('SELECT SUM(amount) FROM payments WHERE status = "approved"')
        total_earnings = cursor.fetchone()[0] or 0
        cursor.execute('SELECT COUNT(*) FROM payments WHERE status = "pending"')
        pending_payments = cursor.fetchone()[0]
        conn.close()
        return {
            'total_users': total_users,
            'total_dramas': total_dramas,
            'total_orders': total_orders,
            'total_earnings': total_earnings,
            'pending_payments': pending_payments
        }
    
    def get_all_users(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT user_id, username, first_name FROM users WHERE is_active = 1')
        rows = cursor.fetchall()
        conn.close()
        users = []
        for row in rows:
            users.append({
                'user_id': row[0],
                'username': row[1],
                'first_name': row[2]
            })
        return users

# Initialize database
db = Database()

def generate_id(prefix: str, length: int = 8) -> str:
    random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))
    return f"{prefix}_{random_str}"

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID

def generate_upi_qr(upi_id: str, name: str, amount: float) -> bytes:
    """Generate UPI QR code"""
    upi_string = f"upi://pay?pa={upi_id}&pn={name}&am={amount}&cu=INR"
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(upi_string)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr.seek(0)
    return img_byte_arr.getvalue()

# ============ MAIN BOT FUNCTIONS ============

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command"""
    user = update.effective_user
    db.add_user(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name
    )
    
    # Check if there's a drama ID in the link
    if context.args:
        drama_id = context.args[0]
        if drama_id.startswith('drama_'):
            await show_drama(update, context, drama_id)
            return
        elif drama_id.startswith('pay_'):
            drama_id = drama_id[4:]
            await show_drama_with_payment(update, context, drama_id)
            return
    
    # Welcome message with all buttons
    welcome_text = f"""
🌟 *Welcome to KdramaEditStudio Premium Link Bot!* 🌟

🎬 *Your Premium K-Drama Source*

Get access to premium K-Dramas with easy UPI payment.

📌 *Features:*
• Browse premium dramas
• Secure UPI payments
• Instant access after approval

*UPI:* `{UPI_ID}`
*UPI Name:* {UPI_NAME}

📢 *Visit our channel:* {CHANNEL_LINK}
"""
    
    keyboard = [
        [InlineKeyboardButton("🎬 Browse Drama", callback_data="browse")],
        [InlineKeyboardButton("📖 Help", callback_data="help")],
        [InlineKeyboardButton("📌 Guide", callback_data="guide")],
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)],
        [InlineKeyboardButton("👤 Contact Admin", callback_data="contact")]
    ]
    
    await update.message.reply_text(
        welcome_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def browse_dramas(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Browse available dramas"""
    query = update.callback_query
    await query.answer()
    
    dramas = db.get_all_dramas()
    
    if not dramas:
        await query.edit_message_text(
            "📚 *No Dramas Available*\n\nNo dramas have been added yet.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
            ]),
            parse_mode='Markdown'
        )
        return
    
    text = "📚 *Available Dramas*\n\nSelect a drama to view:\n"
    
    keyboard = []
    for drama in dramas[:10]:
        caption_preview = drama['caption'][:25] + '...' if len(drama['caption']) > 25 else drama['caption']
        keyboard.append([InlineKeyboardButton(
            f"🎬 {caption_preview} - ₹{drama['price']}",
            callback_data=f"view_{drama['drama_id']}"
        )])
    
    keyboard.append([InlineKeyboardButton("🔄 Refresh", callback_data="browse")])
    keyboard.append([InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")])
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def view_drama(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """View specific drama"""
    query = update.callback_query
    await query.answer()
    
    drama_id = query.data.replace('view_', '')
    drama = db.get_drama(drama_id)
    
    if not drama:
        await query.edit_message_text(
            "❌ *Drama Not Found*\n\nThis drama is no longer available.",
            parse_mode='Markdown'
        )
        return
    
    # Format message
    caption = f"""
🎬 *{drama['caption']}*

💰 *Price: ₹{drama['price']}*

*How to Purchase:*
1️⃣ Click "💰 Pay Now" below
2️⃣ Scan UPI QR code and pay
3️⃣ Send payment screenshot
4️⃣ Get your premium link after admin approval

*UPI:* `{UPI_ID}`
*UPI Name:* {UPI_NAME}
"""
    
    keyboard = [
        [InlineKeyboardButton("💰 Pay Now", callback_data=f"pay_{drama['drama_id']}")],
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)],
        [InlineKeyboardButton("🔄 Back to Browse", callback_data="browse")]
    ]
    
    # Send with thumbnail if available
    if drama['thumbnail_file_id']:
        try:
            await query.message.delete()
            await query.message.reply_photo(
                photo=drama['thumbnail_file_id'],
                caption=caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
            return
        except Exception as e:
            logger.error(f"Error sending photo: {e}")
    
    await query.edit_message_text(
        caption,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def show_drama(update: Update, context: ContextTypes.DEFAULT_TYPE, drama_id: str) -> None:
    """Show drama details when user clicks a link"""
    drama = db.get_drama(drama_id)
    
    if not drama:
        await update.message.reply_text(
            "❌ *Drama Not Found*\n\nThis drama is no longer available.",
            parse_mode='Markdown'
        )
        return
    
    caption = f"""
🎬 *{drama['caption']}*

💰 *Price: ₹{drama['price']}*

*How to Purchase:*
1️⃣ Click "💰 Pay Now" below
2️⃣ Scan UPI QR code and pay
3️⃣ Send payment screenshot
4️⃣ Get your premium link after admin approval

*UPI:* `{UPI_ID}`
*UPI Name:* {UPI_NAME}
"""
    
    keyboard = [
        [InlineKeyboardButton("💰 Pay Now", callback_data=f"pay_{drama['drama_id']}")],
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)]
    ]
    
    if drama['thumbnail_file_id']:
        try:
            await update.message.reply_photo(
                photo=drama['thumbnail_file_id'],
                caption=caption,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
            return
        except Exception as e:
            logger.error(f"Error sending photo: {e}")
    
    await update.message.reply_text(
        caption,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def show_drama_with_payment(update: Update, context: ContextTypes.DEFAULT_TYPE, drama_id: str) -> None:
    """Show drama with payment option directly"""
    drama = db.get_drama(drama_id)
    
    if not drama:
        await update.message.reply_text(
            "❌ *Drama Not Found*\n\nThis drama is no longer available.",
            parse_mode='Markdown'
        )
        return
    
    payment_id = generate_id('pay', 12)
    context.user_data['current_payment'] = {
        'payment_id': payment_id,
        'drama_id': drama_id,
        'amount': drama['price']
    }
    
    try:
        qr_bytes = generate_upi_qr(UPI_ID, UPI_NAME, drama['price'])
        
        caption = f"""
💰 *Payment Details*

🎬 *Drama:* {drama['caption']}
💵 *Amount:* ₹{drama['price']}
📝 *Payment ID:* `{payment_id}`

*Scan QR Code to Pay:*
UPI ID: `{UPI_ID}`
UPI Name: {UPI_NAME}

*Instructions:*
1️⃣ Scan the QR code with any UPI app
2️⃣ Pay ₹{drama['price']}
3️⃣ Click "✅ I Have Paid" below
4️⃣ Send payment screenshot for verification
"""
        
        keyboard = [
            [InlineKeyboardButton("✅ I Have Paid", callback_data=f"paid_{payment_id}")],
            [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)]
        ]
        
        await update.message.reply_photo(
            photo=qr_bytes,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error generating QR: {e}")
        await update.message.reply_text(
            f"""
💰 *Payment Details*

🎬 *Drama:* {drama['caption']}
💵 *Amount:* ₹{drama['price']}
📝 *Payment ID:* `{payment_id}`

*UPI Payment Details:*
🏦 *UPI ID:* `{UPI_ID}`
👤 *Name:* {UPI_NAME}

*Instructions:*
1️⃣ Open your UPI app
2️⃣ Pay ₹{drama['price']} to {UPI_ID}
3️⃣ Click "✅ I Have Paid" below
4️⃣ Send payment screenshot
""",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ I Have Paid", callback_data=f"paid_{payment_id}")],
                [InlineKeyboardButton("📢 Join Channel", url=CHANNEL_LINK)]
            ]),
            parse_mode='Markdown'
        )

async def pay_drama(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle Pay Now button - Show QR code"""
    query = update.callback_query
    await query.answer()
    
    drama_id = query.data.replace('pay_', '')
    drama = db.get_drama(drama_id)
    
    if not drama:
        await query.edit_message_text("❌ *Drama Not Found*", parse_mode='Markdown')
        return
    
    payment_id = generate_id('pay', 12)
    context.user_data['current_payment'] = {
        'payment_id': payment_id,
        'drama_id': drama_id,
        'amount': drama['price']
    }
    
    try:
        qr_bytes = generate_upi_qr(UPI_ID, UPI_NAME, drama['price'])
        
        caption = f"""
💰 *Payment Details*

🎬 *Drama:* {drama['caption']}
💵 *Amount:* ₹{drama['price']}
📝 *Payment ID:* `{payment_id}`

*Scan QR Code to Pay:*
UPI ID: `{UPI_ID}`
UPI Name: {UPI_NAME}

*Instructions:*
1️⃣ Scan the QR code with any UPI app
2️⃣ Pay ₹{drama['price']}
3️⃣ Click "✅ I Have Paid" below
4️⃣ Send payment screenshot for verification
"""
        
        keyboard = [
            [InlineKeyboardButton("✅ I Have Paid", callback_data=f"paid_{payment_id}")],
            [InlineKeyboardButton("🔙 Back to Drama", callback_data=f"back_{drama_id}")]
        ]
        
        await query.message.delete()
        await query.message.reply_photo(
            photo=qr_bytes,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    except Exception as e:
        logger.error(f"Error generating QR: {e}")
        await query.edit_message_text(
            f"""
💰 *Payment Details*

🎬 *Drama:* {drama['caption']}
💵 *Amount:* ₹{drama['price']}
📝 *Payment ID:* `{payment_id}`

*UPI Payment Details:*
🏦 *UPI ID:* `{UPI_ID}`
👤 *Name:* {UPI_NAME}

*Instructions:*
1️⃣ Open your UPI app
2️⃣ Pay ₹{drama['price']} to {UPI_ID}
3️⃣ Click "✅ I Have Paid" below
4️⃣ Send payment screenshot
""",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ I Have Paid", callback_data=f"paid_{payment_id}")],
                [InlineKeyboardButton("🔙 Back", callback_data=f"back_{drama_id}")]
            ]),
            parse_mode='Markdown'
        )

async def payment_done(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle I Have Paid button - Ask for screenshot"""
    query = update.callback_query
    await query.answer()
    
    payment_id = query.data.replace('paid_', '')
    context.user_data['current_payment_id'] = payment_id
    context.user_data['awaiting_screenshot'] = True
    
    await query.edit_message_text(
        f"📸 *Send Payment Screenshot*\n\n"
        f"Payment ID: `{payment_id}`\n\n"
        f"Please send a screenshot of your UPI payment confirmation.\n\n"
        f"*The screenshot should clearly show:*\n"
        f"• UPI ID: {UPI_ID}\n"
        f"• Amount paid\n"
        f"• Transaction ID\n"
        f"• Date and time\n\n"
        f"*Send the screenshot as a photo.*",
        parse_mode='Markdown'
    )

async def handle_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle payment screenshot from user"""
    user_id = update.effective_user.id
    
    if not context.user_data.get('awaiting_screenshot'):
        await update.message.reply_text(
            "❌ *No Active Payment*\n\nPlease start a payment first.",
            parse_mode='Markdown'
        )
        return
    
    if not context.user_data.get('current_payment_id'):
        await update.message.reply_text(
            "❌ *No Active Payment*\n\nPlease start a payment first.",
            parse_mode='Markdown'
        )
        return
    
    if not update.message.photo:
        await update.message.reply_text(
            "❌ *Please send a photo*\n\nSend the payment screenshot as a photo.",
            parse_mode='Markdown'
        )
        return
    
    payment_id = context.user_data['current_payment_id']
    payment_data = context.user_data.get('current_payment', {})
    photo = update.message.photo[-1]
    
    if payment_data.get('payment_id') != payment_id:
        await update.message.reply_text(
            "❌ *Invalid Payment*\n\nPlease start a new payment.",
            parse_mode='Markdown'
        )
        context.user_data.pop('awaiting_screenshot', None)
        context.user_data.pop('current_payment_id', None)
        context.user_data.pop('current_payment', None)
        return
    
    success = db.add_payment(
        payment_id=payment_id,
        user_id=user_id,
        drama_id=payment_data['drama_id'],
        amount=payment_data['amount'],
        screenshot_id=photo.file_id
    )
    
    if success:
        context.user_data.pop('awaiting_screenshot', None)
        context.user_data.pop('current_payment_id', None)
        drama_id = context.user_data.pop('current_payment', {}).get('drama_id')
        
        await update.message.reply_text(
            "✅ *Payment Screenshot Received!* 📸\n\n"
            "Your payment is being verified by the admin.\n"
            "You will receive your premium link shortly.\n\n"
            "*Thank you for your purchase!* 🙏",
            parse_mode='Markdown'
        )
        
        # Get drama details
        drama = db.get_drama(payment_data['drama_id'])
        user = update.effective_user
        
        # Notify admin
        try:
            admin_msg = f"""
🔔 *New Payment Request*

👤 *User:* @{user.username or 'N/A'} 
🆔 *User ID:* `{user_id}`
🎬 *Drama:* {drama['caption'] if drama else 'Unknown'}
💰 *Amount:* ₹{payment_data['amount']}
📝 *Payment ID:* `{payment_id}`

*Please verify the payment screenshot and approve or reject.*
"""
            
            keyboard = [
                [InlineKeyboardButton("✅ Approve", callback_data=f"approve_{payment_id}")],
                [InlineKeyboardButton("❌ Reject", callback_data=f"reject_{payment_id}")]
            ]
            
            await context.bot.send_photo(
                chat_id=ADMIN_ID,
                photo=photo.file_id,
                caption=admin_msg,
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
            
        except Exception as e:
            logger.error(f"Error notifying admin: {e}")
            await update.message.reply_text(
                f"⚠️ *Admin Notification Failed*\n\nPlease contact admin directly: {ADMIN_USERNAME}",
                parse_mode='Markdown'
            )
    else:
        await update.message.reply_text(
            "❌ *Payment Error*\n\nThere was an error processing your payment. Please try again or contact admin.",
            parse_mode='Markdown'
        )

async def back_to_drama(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Go back to drama view"""
    query = update.callback_query
    await query.answer()
    
    drama_id = query.data.replace('back_', '')
    drama = db.get_drama(drama_id)
    
    if not drama:
        await query.edit_message_text("❌ *Drama Not Found*", parse_mode='Markdown')
        return
    
    await view_drama(update, context)

# ============ ADMIN FUNCTIONS ============

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Admin panel"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    stats = db.get_statistics()
    
    text = f"""
🔧 *Admin Panel*

📊 *Statistics:*
👥 Total Users: {stats['total_users']}
📚 Total Dramas: {stats['total_dramas']}
📦 Total Orders: {stats['total_orders']}
💰 Total Earnings: ₹{stats['total_earnings']}
⏳ Pending Payments: {stats['pending_payments']}

*Admin Actions:*
"""
    
    keyboard = [
        [InlineKeyboardButton("📁 Add Drama", callback_data="admin_add")],
        [InlineKeyboardButton("📚 Drama List", callback_data="admin_list")],
        [InlineKeyboardButton("💳 Pending Payments", callback_data="admin_payments")],
        [InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton("📊 Statistics", callback_data="admin_stats")],
        [InlineKeyboardButton("⚙️ Settings", callback_data="admin_settings")]
    ]
    
    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def admin_add_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start add drama process"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    await query.edit_message_text(
        "📁 *Add New Drama*\n\n"
        "*Step 1/4:* Send the thumbnail image.\n\n"
        "Send a photo or /cancel to cancel.",
        parse_mode='Markdown'
    )
    return WAITING_THUMBNAIL

async def add_thumbnail(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle thumbnail"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    if not update.message.photo:
        await update.message.reply_text(
            "❌ *Please send a photo*",
            parse_mode='Markdown'
        )
        return WAITING_THUMBNAIL
    
    photo = update.message.photo[-1]
    context.user_data['drama_thumbnail'] = photo.file_id
    
    await update.message.reply_text(
        "✅ *Thumbnail received!*\n\n"
        "*Step 2/4:* Send the drama caption/description.\n\n"
        "Example: Till The End Of The Moon EP 01 - Hindi Dubbed",
        parse_mode='Markdown'
    )
    return WAITING_CAPTION

async def add_caption(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle caption"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    context.user_data['drama_caption'] = update.message.text
    
    await update.message.reply_text(
        "✅ *Caption received!*\n\n"
        "*Step 3/4:* Send the original Terabox/cloud link.\n\n"
        "Example: https://terabox.com/example",
        parse_mode='Markdown'
    )
    return WAITING_LINK

async def add_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle link"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    context.user_data['drama_link'] = update.message.text
    
    await update.message.reply_text(
        "✅ *Link received!*\n\n"
        "*Step 4/4:* Set the price in ₹.\n\n"
        "Example: 20",
        parse_mode='Markdown'
    )
    return WAITING_PRICE

async def add_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle price and save drama"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    try:
        price = float(update.message.text)
        if price <= 0:
            raise ValueError
    except:
        await update.message.reply_text(
            "❌ *Invalid Price*\n\nPlease enter a valid number greater than 0.",
            parse_mode='Markdown'
        )
        return WAITING_PRICE
    
    drama_id = generate_id('drama', 10)
    
    success = db.add_drama(
        drama_id=drama_id,
        thumbnail_file_id=context.user_data.get('drama_thumbnail', ''),
        caption=context.user_data['drama_caption'],
        original_link=context.user_data['drama_link'],
        price=price
    )
    
    if success:
        # ✅ IMPORTANT: Links with correct bot username
        drama_link = f"https://t.me/{BOT_USERNAME}?start={drama_id}"
        payment_link = f"https://t.me/{BOT_USERNAME}?start=pay_{drama_id}"
        
        await update.message.reply_text(
            f"✅ *Drama Added Successfully!* 🎉\n\n"
            f"📝 *ID:* `{drama_id}`\n"
            f"🎬 *Caption:* {context.user_data['drama_caption']}\n"
            f"💰 *Price:* ₹{price}\n\n"
            f"🔗 *Drama Link:*\n`{drama_link}`\n\n"
            f"💰 *Payment Link:*\n`{payment_link}`\n\n"
            f"*Share the payment link with users to purchase.*",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text(
            "❌ *Failed to add drama*\n\nDatabase error occurred.",
            parse_mode='Markdown'
        )
    
    context.user_data.clear()
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel conversation"""
    await update.message.reply_text(
        "❌ *Cancelled*",
        parse_mode='Markdown'
    )
    context.user_data.clear()
    return ConversationHandler.END

async def admin_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show drama list for admin"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    dramas = db.get_all_dramas()
    
    if not dramas:
        await query.edit_message_text(
            "📚 *No Dramas*\n\nAdd a drama using 'Add Drama'.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back", callback_data="admin_back")]
            ]),
            parse_mode='Markdown'
        )
        return
    
    text = "📚 *Drama List*\n\n"
    for i, drama in enumerate(dramas[:10], 1):
        text += f"{i}. {drama['caption'][:30]}...\n   💰 ₹{drama['price']}\n   🔗 /start {drama['drama_id']}\n\n"
    
    keyboard = []
    for drama in dramas[:10]:
        keyboard.append([InlineKeyboardButton(
            f"📝 {drama['caption'][:25]}... - ₹{drama['price']}",
            callback_data=f"admin_edit_{drama['drama_id']}"
        )])
    
    keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="admin_back")])
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def admin_edit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Edit drama options"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    drama_id = query.data.replace('admin_edit_', '')
    drama = db.get_drama(drama_id)
    
    if not drama:
        await query.edit_message_text("❌ *Drama Not Found*", parse_mode='Markdown')
        return
    
    drama_link = f"https://t.me/{BOT_USERNAME}?start={drama_id}"
    payment_link = f"https://t.me/{BOT_USERNAME}?start=pay_{drama_id}"
    
    text = f"""
📝 *Edit Drama*

🎬 *Caption:* {drama['caption']}
💰 *Price:* ₹{drama['price']}
🆔 *ID:* `{drama_id}`

🔗 *Drama Link:* `{drama_link}`
💰 *Payment Link:* `{payment_link}`

*Actions:*
"""
    
    keyboard = [
        [InlineKeyboardButton("💰 Change Price", callback_data=f"admin_price_{drama_id}")],
        [InlineKeyboardButton("🗑️ Delete Drama", callback_data=f"admin_delete_{drama_id}")],
        [InlineKeyboardButton("🔗 Copy Drama Link", callback_data=f"admin_link_{drama_id}")],
        [InlineKeyboardButton("🔙 Back", callback_data="admin_list")]
    ]
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def admin_delete(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Delete drama"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    drama_id = query.data.replace('admin_delete_', '')
    
    if db.update_drama(drama_id, is_active=0):
        await query.edit_message_text(
            f"✅ *Drama Deleted*\n\nID: `{drama_id}`",
            parse_mode='Markdown'
        )
    else:
        await query.edit_message_text("❌ *Delete Failed*", parse_mode='Markdown')

async def admin_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show drama link"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    drama_id = query.data.replace('admin_link_', '')
    drama_link = f"https://t.me/{BOT_USERNAME}?start={drama_id}"
    payment_link = f"https://t.me/{BOT_USERNAME}?start=pay_{drama_id}"
    
    await query.edit_message_text(
        f"🔗 *Drama Links*\n\n"
        f"📱 *Drama Link:*\n`{drama_link}`\n\n"
        f"💰 *Payment Link:*\n`{payment_link}`\n\n"
        f"*Share these links with users.*",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Back", callback_data=f"admin_edit_{drama_id}")]
        ]),
        parse_mode='Markdown'
    )

async def admin_price_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start change price"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    drama_id = query.data.replace('admin_price_', '')
    context.user_data['price_drama_id'] = drama_id
    
    await query.edit_message_text(
        f"💰 *Change Price*\n\nEnter new price in ₹:",
        parse_mode='Markdown'
    )
    return WAITING_CHANGE_PRICE

async def admin_price_change(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle price change"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    try:
        new_price = float(update.message.text)
        if new_price <= 0:
            raise ValueError
    except:
        await update.message.reply_text(
            "❌ *Invalid Price*\n\nPlease enter a valid number.",
            parse_mode='Markdown'
        )
        return WAITING_CHANGE_PRICE
    
    drama_id = context.user_data.get('price_drama_id')
    if not drama_id:
        await update.message.reply_text("❌ *Error*", parse_mode='Markdown')
        return ConversationHandler.END
    
    if db.update_drama(drama_id, price=new_price):
        await update.message.reply_text(
            f"✅ *Price Updated!*\n\nNew Price: ₹{new_price}",
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text("❌ *Update Failed*", parse_mode='Markdown')
    
    context.user_data.clear()
    return ConversationHandler.END

async def admin_payments(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show pending payments"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    payments = db.get_pending_payments()
    
    if not payments:
        await query.edit_message_text(
            "✅ *No Pending Payments*",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 Back", callback_data="admin_back")]
            ]),
            parse_mode='Markdown'
        )
        return
    
    text = "💳 *Pending Payments*\n\n"
    for p in payments[:5]:
        drama = db.get_drama(p['drama_id'])
        text += f"🔹 *ID:* `{p['payment_id']}`\n"
        text += f"   *User:* `{p['user_id']}`\n"
        text += f"   *Drama:* {drama['caption'][:30] if drama else 'Unknown'}\n"
        text += f"   *Amount:* ₹{p['amount']}\n\n"
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Refresh", callback_data="admin_payments")],
            [InlineKeyboardButton("🔙 Back", callback_data="admin_back")]
        ]),
        parse_mode='Markdown'
    )

async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start broadcast"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    await query.edit_message_text(
        "📢 *Broadcast Message*\n\n"
        "Send the message to broadcast to all users.\n"
        "Send /cancel to cancel.",
        parse_mode='Markdown'
    )
    return WAITING_BROADCAST

async def send_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Send broadcast"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("❌ *Unauthorized*", parse_mode='Markdown')
        return ConversationHandler.END
    
    text = update.message.text
    users = db.get_all_users()
    
    if not users:
        await update.message.reply_text("❌ *No Users*", parse_mode='Markdown')
        return ConversationHandler.END
    
    sent = 0
    failed = 0
    
    await update.message.reply_text(
        f"📢 *Broadcasting...*\n\nTotal users: {len(users)}",
        parse_mode='Markdown'
    )
    
    for user in users:
        try:
            await context.bot.send_message(
                chat_id=user['user_id'],
                text=f"📢 *Announcement*\n\n{text}",
                parse_mode='Markdown'
            )
            sent += 1
        except:
            failed += 1
    
    await update.message.reply_text(
        f"✅ *Broadcast Complete!*\n\n"
        f"📤 Sent: {sent}\n"
        f"❌ Failed: {failed}",
        parse_mode='Markdown'
    )
    return ConversationHandler.END

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show statistics"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    stats = db.get_statistics()
    
    text = f"""
📊 *Detailed Statistics*

👥 *Users:* {stats['total_users']}
📚 *Dramas:* {stats['total_dramas']}
📦 *Orders:* {stats['total_orders']}
💰 *Earnings:* ₹{stats['total_earnings']}
⏳ *Pending Payments:* {stats['pending_payments']}

*Last Updated:* {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Refresh", callback_data="admin_stats")],
            [InlineKeyboardButton("🔙 Back", callback_data="admin_back")]
        ]),
        parse_mode='Markdown'
    )

async def admin_settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show settings"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    text = f"""
⚙️ *Bot Settings*

🤖 *Bot:* @{BOT_USERNAME}
👤 *Admin:* {ADMIN_USERNAME}
📢 *Channel:* {CHANNEL_USERNAME}
💳 *UPI ID:* `{UPI_ID}`
👤 *UPI Name:* {UPI_NAME}

*Note:* Settings can only be changed in the source code.
"""
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Back", callback_data="admin_back")]
        ]),
        parse_mode='Markdown'
    )

async def admin_back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Back to admin panel"""
    query = update.callback_query
    await query.answer()
    await admin_panel(update, context)

# ============ APPROVAL FUNCTIONS ============

async def approve_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Approve payment and deliver link"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    payment_id = query.data.replace('approve_', '')
    payment = db.get_payment(payment_id)
    
    if not payment:
        await query.edit_message_text("❌ *Payment Not Found*", parse_mode='Markdown')
        return
    
    if db.approve_payment(payment_id):
        drama = db.get_drama(payment['drama_id'])
        order_id = generate_id('ord', 12)
        db.add_order(order_id, payment['user_id'], payment['drama_id'], payment_id)
        
        try:
            user_msg = f"""
✅ *Payment Verified!* 🎉

🎬 *Drama:* {drama['caption']}
💰 *Amount:* ₹{payment['amount']}
📝 *Order ID:* `{order_id}`

*Your Premium Link:*
🔗 {drama['original_link']}

*How to Access:*
1. Click the link above
2. Download your content
3. Enjoy! 🎬

*Thank you for choosing KdramaEditStudio!* 🌟

📢 *Join our channel:* {CHANNEL_LINK}
"""
            
            await context.bot.send_message(
                chat_id=payment['user_id'],
                text=user_msg,
                parse_mode='Markdown'
            )
            
            await query.edit_message_text(
                f"✅ *Payment Approved!*\n\n"
                f"📝 *Payment ID:* `{payment_id}`\n"
                f"👤 *User:* `{payment['user_id']}`\n"
                f"🎬 *Drama:* {drama['caption']}\n"
                f"💰 *Amount:* ₹{payment['amount']}\n\n"
                f"*Link delivered successfully!* ✅",
                parse_mode='Markdown'
            )
            await query.message.edit_reply_markup(reply_markup=None)
            
        except Exception as e:
            logger.error(f"Error delivering link: {e}")
            await query.edit_message_text(
                f"⚠️ *Payment Approved but link delivery failed.*\n\n"
                f"User ID: `{payment['user_id']}`\n"
                f"Drama: {drama['caption']}\n"
                f"Link: {drama['original_link']}\n\n"
                f"*Please send the link manually to the user.*",
                parse_mode='Markdown'
            )
    else:
        await query.edit_message_text("❌ *Approval Failed*", parse_mode='Markdown')

async def reject_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reject payment"""
    query = update.callback_query
    await query.answer()
    
    if not is_admin(update.effective_user.id):
        await query.edit_message_text("❌ *Unauthorized*", parse_mode='Markdown')
        return
    
    payment_id = query.data.replace('reject_', '')
    payment = db.get_payment(payment_id)
    
    if not payment:
        await query.edit_message_text("❌ *Payment Not Found*", parse_mode='Markdown')
        return
    
    if db.reject_payment(payment_id):
        try:
            await context.bot.send_message(
                chat_id=payment['user_id'],
                text=f"❌ *Payment Rejected*\n\n"
                     f"📝 *Payment ID:* `{payment_id}`\n\n"
                     f"Your payment could not be verified.\n"
                     f"Please contact admin for assistance.\n\n"
                     f"*Contact:* {ADMIN_USERNAME}",
                parse_mode='Markdown'
            )
        except:
            pass
        
        await query.edit_message_text(
            f"❌ *Payment Rejected*\n\n"
            f"📝 *Payment ID:* `{payment_id}`\n"
            f"👤 *User:* `{payment['user_id']}`\n\n"
            f"*User has been notified.*",
            parse_mode='Markdown'
        )
        await query.message.edit_reply_markup(reply_markup=None)
    else:
        await query.edit_message_text("❌ *Rejection Failed*", parse_mode='Markdown')

# ============ HELP & OTHER COMMANDS ============

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Help command"""
    await update.message.reply_text(
        f"""
📖 *Help & Support*

*How to Purchase a Drama:*

1️⃣ Click on a drama link or Browse
2️⃣ View drama details and price
3️⃣ Click "💰 Pay Now"
4️⃣ Scan UPI QR code or use UPI ID
5️⃣ Pay the amount
6️⃣ Click "✅ I Have Paid"
7️⃣ Send payment screenshot
8️⃣ Wait for admin approval
9️⃣ Receive your premium link!

*UPI Details:*
ID: `{UPI_ID}`
Name: {UPI_NAME}

*Commands:*
/start - Start the bot
/help - Show this help
/orders - View your orders
/admin - Admin panel (admin only)

*Need Help?*
Contact: {ADMIN_USERNAME}
Join Channel: {CHANNEL_LINK}
""",
        parse_mode='Markdown'
    )

async def orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """View user orders"""
    user_id = update.effective_user.id
    orders = db.get_user_orders(user_id)
    
    if not orders:
        await update.message.reply_text(
            "📦 *No Orders Yet*\n\n"
            "You haven't purchased any dramas yet.\n"
            "Browse dramas or click a link to start!",
            parse_mode='Markdown'
        )
        return
    
    text = "📦 *Your Orders*\n\n"
    for order in orders[:5]:
        text += f"🔹 *{order['caption'][:30]}...*\n"
        text += f"   📅 {order['delivered_date'][:10]}\n"
        text += f"   🆔 `{order['order_id']}`\n\n"
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def help_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Help callback"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        f"""
📖 *Help & Support*

*How to Purchase:*

1️⃣ Browse dramas or click a link
2️⃣ View drama details
3️⃣ Click "💰 Pay Now"
4️⃣ Scan UPI QR code
5️⃣ Pay the amount
6️⃣ Click "✅ I Have Paid"
7️⃣ Send payment screenshot
8️⃣ Get premium link after approval

*UPI:* `{UPI_ID}`
*UPI Name:* {UPI_NAME}

*Commands:*
/start - Start the bot
/help - Show help
/orders - View orders
/admin - Admin panel

*Contact:* {ADMIN_USERNAME}
""",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
        ]),
        parse_mode='Markdown'
    )

async def guide(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Guide callback"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        f"""
📌 *User Guide*

*Step-by-Step Instructions:*

1️⃣ *Browse or Click Link*
   • Use 🎬 Browse Drama button
   • Or click a shared drama link

2️⃣ *View Drama Details*
   • See thumbnail, description, price
   • Click "💰 Pay Now" to purchase

3️⃣ *Make Payment*
   • Scan UPI QR code
   • UPI ID: `{UPI_ID}`
   • Pay the required amount

4️⃣ *Send Screenshot*
   • Click "✅ I Have Paid"
   • Send payment screenshot
   • Wait for admin verification

5️⃣ *Receive Link*
   • Admin verifies payment
   • You get your premium link!
   • Click to access your drama

*Tips:*
• Join channel before purchasing
• Keep payment screenshot ready
• Contact admin if issues

*Contact:* {ADMIN_USERNAME}
*Channel:* {CHANNEL_LINK}
""",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
        ]),
        parse_mode='Markdown'
    )

async def contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Contact admin"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        f"👤 *Contact Admin*\n\n"
        f"📱 *Username:* {ADMIN_USERNAME}\n"
        f"🆔 *Admin ID:* `{ADMIN_ID}`\n\n"
        f"*For faster support, please provide:*\n"
        f"• Your payment ID\n"
        f"• Drama name\n"
        f"• Any issue details\n\n"
        f"*Response Time:* Usually within 24 hours.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
        ]),
        parse_mode='Markdown'
    )

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Main menu"""
    query = update.callback_query
    await query.answer()
    await start(update, context)

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Error handler"""
    logger.error(f"Error: {context.error}")
    try:
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "⚠️ *An error occurred*\n\n"
                "Please try again or contact admin.\n"
                f"Admin: {ADMIN_USERNAME}",
                parse_mode='Markdown'
            )
    except:
        pass

# ============ MAIN ============

def main():
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Conversation handlers
    add_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_add_start, pattern="^admin_add$")],
        states={
            WAITING_THUMBNAIL: [MessageHandler(filters.PHOTO, add_thumbnail), CommandHandler("cancel", cancel)],
            WAITING_CAPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_caption), CommandHandler("cancel", cancel)],
            WAITING_LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_link), CommandHandler("cancel", cancel)],
            WAITING_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_price), CommandHandler("cancel", cancel)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    broadcast_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_broadcast, pattern="^admin_broadcast$")],
        states={
            WAITING_BROADCAST: [MessageHandler(filters.TEXT & ~filters.COMMAND, send_broadcast), CommandHandler("cancel", cancel)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    price_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_price_start, pattern="^admin_price_")],
        states={
            WAITING_CHANGE_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_price_change), CommandHandler("cancel", cancel)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    # Commands
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CommandHandler("orders", orders))
    
    # Conversation handlers
    application.add_handler(add_conv)
    application.add_handler(broadcast_conv)
    application.add_handler(price_conv)
    
    # Callback handlers
    application.add_handler(CallbackQueryHandler(browse_dramas, pattern="^browse$"))
    application.add_handler(CallbackQueryHandler(view_drama, pattern="^view_"))
    application.add_handler(CallbackQueryHandler(pay_drama, pattern="^pay_"))
    application.add_handler(CallbackQueryHandler(payment_done, pattern="^paid_"))
    application.add_handler(CallbackQueryHandler(back_to_drama, pattern="^back_"))
    application.add_handler(CallbackQueryHandler(approve_payment, pattern="^approve_"))
    application.add_handler(CallbackQueryHandler(reject_payment, pattern="^reject_"))
    
    # Admin callbacks
    application.add_handler(CallbackQueryHandler(admin_list, pattern="^admin_list$"))
    application.add_handler(CallbackQueryHandler(admin_edit, pattern="^admin_edit_"))
    application.add_handler(CallbackQueryHandler(admin_delete, pattern="^admin_delete_"))
    application.add_handler(CallbackQueryHandler(admin_link, pattern="^admin_link_"))
    application.add_handler(CallbackQueryHandler(admin_payments, pattern="^admin_payments$"))
    application.add_handler(CallbackQueryHandler(admin_stats, pattern="^admin_stats$"))
    application.add_handler(CallbackQueryHandler(admin_settings, pattern="^admin_settings$"))
    application.add_handler(CallbackQueryHandler(admin_back, pattern="^admin_back$"))
    
    # User callbacks
    application.add_handler(CallbackQueryHandler(help_callback, pattern="^help$"))
    application.add_handler(CallbackQueryHandler(guide, pattern="^guide$"))
    application.add_handler(CallbackQueryHandler(contact, pattern="^contact$"))
    application.add_handler(CallbackQueryHandler(main_menu, pattern="^main_menu$"))
    
    # Message handlers
    application.add_handler(MessageHandler(filters.PHOTO, handle_screenshot))
    
    # Error handler
    application.add_error_handler(error_handler)
    
    logger.info("=" * 50)
    logger.info("🤖 Bot Started Successfully!")
    logger.info(f"📱 Bot: @{BOT_USERNAME}")
    logger.info(f"👤 Admin: {ADMIN_USERNAME} (ID: {ADMIN_ID})")
    logger.info(f"📢 Channel: {CHANNEL_USERNAME}")
    logger.info(f"💳 UPI: {UPI_ID}")
    logger.info("=" * 50)
    
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()