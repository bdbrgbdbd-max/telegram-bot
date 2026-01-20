#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# أداة استخباراتية مفتوحة المصدر لجمع المعلومات عن الأرقام الهاتفية
# للأغراض التعليمية والأمنية فقط - مخصص للاختبار الأخلاقي

import asyncio
import aiohttp
import json
import phonenumbers
from phonenumbers import carrier, timezone, geocoder
import requests
from telethon import TelegramClient, events
from telethon.sessions import StringSession
import sqlite3
import re
import os
from datetime import datetime
import logging

# إعدادات البوت
API_ID = 2040  # استخدم API ID من my.telegram.org
API_HASH = 'b18441a1ff607e10a989891a5462e627'  # استخدم API HASH من my.telegram.org
BOT_TOKEN = 'PUT_YOUR_NEW_BOT_TOKEN_HERE'  # ← الصق التوكن الجديد هنا فقط
PHONE_NUMBER_DB = 'phone_numbers.db'

# إعداد قاعدة البيانات
def setup_database():
    conn = sqlite3.connect(PHONE_NUMBER_DB)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS intelligence (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone_number TEXT UNIQUE,
        country TEXT,
        carrier TEXT,
        timezone TEXT,
        valid BOOLEAN,
        telegram_found BOOLEAN,
        telegram_id TEXT,
        username TEXT,
        first_name TEXT,
        last_name TEXT,
        bio TEXT,
        common_groups TEXT,
        social_media TEXT,
        emails TEXT,
        breach_data TEXT,
        scan_date TIMESTAMP
    )''')
    conn.commit()
    conn.close()

def analyze_phone_number(phone_number):
    info = {}
    try:
        parsed_number = phonenumbers.parse(phone_number, None)
        info['valid'] = phonenumbers.is_valid_number(parsed_number)
        info['country'] = geocoder.description_for_number(parsed_number, "ar")
        info['carrier'] = carrier.name_for_number(parsed_number, "ar")
        info['timezone'] = str(timezone.time_zones_for_number(parsed_number))
        info['country_code'] = parsed_number.country_code
        info['national_number'] = parsed_number.national_number
        info['type'] = str(phonenumbers.number_type(parsed_number))
    except Exception as e:
        info['error'] = str(e)
    return info

async def check_breaches(phone_number, session):
    url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{phone_number}"
    headers = {'User-Agent': 'Telegram-Intelligence-Bot','hibp-api-key': ''}
    try:
        async with session.get(url, headers=headers) as response:
            if response.status == 200:
                return await response.json()
    except:
        pass
    return []

async def search_social_media(phone_number, session):
    social_links = {
        'facebook': f'https://www.facebook.com/search/people/?q={phone_number}',
        'twitter': f'https://twitter.com/search?q={phone_number}',
        'instagram': f'https://www.instagram.com/accounts/account_recovery/?phone_number={phone_number}',
        'whatsapp': f'https://wa.me/{phone_number}',
        'truecaller': f'https://www.truecaller.com/search/{phone_number}',
        'signal': f'https://signal.me/#p/{phone_number}'
    }
    results = {}
    for platform, url in social_links.items():
        try:
            async with session.get(url, timeout=5) as response:
                if response.status == 200:
                    results[platform] = url
        except:
            continue
    return results

async def search_telegram_contacts(client, phone_number):
    try:
        user = await client.get_entity(phone_number)
        user_info = {
            'id': user.id,
            'username': user.username,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'bio': getattr(user, 'about', ''),
            'premium': getattr(user, 'premium', False),
            'scam': getattr(user, 'scam', False),
            'verified': getattr(user, 'verified', False),
            'restricted': getattr(user, 'restricted', False),
            'status': str(getattr(user, 'status', '')),
            'photo': bool(user.photo),
            'found': True
        }
        try:
            common = await client.get_common_chats(user.id)
            user_info['common_chats'] = [chat.title for chat in common[:5]]
        except:
            user_info['common_chats'] = [Use this token to access the HTTP API: 8559728869:AAECPLYMe0hlC3kG1LPC9CN0]
        return user_info
    except Exception as e:
        return {'found': False, 'error': str(e)}

def save_to_database(phone_number, data):
    conn = sqlite3.connect(PHONE_NUMBER_DB)
    cursor = conn.cursor()
    cursor.execute('''INSERT OR REPLACE INTO intelligence 
        (phone_number, country, carrier, timezone, valid, 
         telegram_found, telegram_id, username, first_name, 
         last_name, bio, common_groups, social_media, 
         emails, breach_data, scan_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (
            phone_number,
            data.get('basic_info', {}).get('country'),
            data.get('basic_info', {}).get('carrier'),
            data.get('basic_info', {}).get('timezone'),
            data.get('basic_info', {}).get('valid'),
            data.get('telegram_info', {}).get('found', False),
            str(data.get('telegram_info', {}).get('id', '')),
            data.get('telegram_info', {}).get('username', ''),
            data.get('telegram_info', {}).get('first_name', ''),
            data.get('telegram_info', {}).get('last_name', ''),
            data.get('telegram_info', {}).get('bio', ''),
            json.dumps(data.get('telegram_info', {}).get('common_chats', [])),
            json.dumps(data.get('social_media', {})),
            json.dumps(data.get('emails', [])),
            json.dumps(data.get('breaches', [])),
            datetime.now()
        ))
    conn.commit()
    conn.close()

async def main():
    setup_database()
    client = TelegramClient(StringSession(), API_ID, API_HASH)
    await client.start(bot_token=BOT_TOKEN)
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())