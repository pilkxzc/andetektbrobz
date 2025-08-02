import asyncio
import aiohttp
import logging

async def check_proxy(proxy_str):
    """
    Checks a single proxy (HTTP/SOCKS).
    Returns a tuple: (is_alive, ip, country)
    """
    proxy_url = f"http://{proxy_str}"
    try:
        async with aiohttp.ClientSession() as session:
            # Using a known IP-checking service
            async with session.get('https://api.ipify.org?format=json', proxy=proxy_url, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    ip = data.get('ip')
                    country = await get_country_from_ip(ip, session)
                    logging.info(f"Проксі {proxy_str} працює. IP: {ip} ({country})")
                    return (True, ip, country)
    except Exception as e:
        # This could be a timeout, connection error, etc.
        # SOCKS proxy check would require a different library like aiosocks
        # For now, we'll just mark it as failed if aiohttp fails.
        logging.warning(f"Помилка перевірки проксі {proxy_str}: {e}")
        return (False, None, None)
    return (False, None, None)

async def get_country_from_ip(ip, session):
    """Gets country from IP using a free API."""
    if not ip:
        return 'N/A'
    try:
        async with session.get(f'http://ip-api.com/json/{ip}') as response:
            if response.status == 200:
                data = await response.json()
                return data.get('country', 'N/A')
    except Exception:
        return 'N/A'
    return 'N/A'

async def check_all_proxies(proxies):
    """Checks a list of proxy strings concurrently."""
    tasks = [check_proxy(p['value']) for p in proxies]
    results = await asyncio.gather(*tasks)
    
    updated_proxies = []
    for proxy, result in zip(proxies, results):
        is_alive, ip, country = result
        proxy['status'] = f"Онлайн ({country})" if is_alive else "Офлайн"
        updated_proxies.append(proxy)
        
    return updated_proxies
