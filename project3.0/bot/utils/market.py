import aiohttp
import ccxt.async_support as ccxt

class MarketData:
    def __init__(self):
        self.exchange = None
    
    async def connect(self):
        """Подключение к бирже (Binance по умолчанию)"""
        self.exchange = ccxt.binance({
            'enableRateLimit': True,
            'options': {
                'defaultType': 'spot',
            }
        })
    
    async def close(self):
        """Закрытие соединения"""
        if self.exchange:
            await self.exchange.close()
    
    async def get_ohlcv(self, symbol: str, timeframe: str = '1h', limit: int = 100):
        """Получение OHLCV данных"""
        if not self.exchange:
            await self.connect()
        
        try:
            ohlcv = await self.exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
            return ohlcv
        except Exception as e:
            print(f"Error fetching OHLCV: {e}")
            return []
    
    async def get_ticker(self, symbol: str):
        """Получение текущей цены"""
        if not self.exchange:
            await self.connect()
        
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            return ticker
        except Exception as e:
            print(f"Error fetching ticker: {e}")
            return None
    
    async def get_market_data(self, symbol: str, timeframe: str = '1h') -> dict:
        """Получение полных рыночных данных для анализа"""
        ohlcv = await self.get_ohlcv(symbol, timeframe, limit=100)
        ticker = await self.get_ticker(symbol)
        
        if not ohlcv or not ticker:
            return {}
        
        # Анализ данных
        candles = []
        for o in ohlcv:
            candles.append({
                'timestamp': o[0],
                'open': o[1],
                'high': o[2],
                'low': o[3],
                'close': o[4],
                'volume': o[5]
            })
        
        # Вычисление ключевых уровней
        highs = [c['high'] for c in candles[-20:]]
        lows = [c['low'] for c in candles[-20:]]
        
        swing_high = max(highs)
        swing_low = min(lows)
        
        current_price = ticker['last']
        
        # Поиск FVG (упрощенно)
        fvg_zones = []
        for i in range(len(candles) - 2):
            curr = candles[i]
            prev = candles[i + 1]
            
            # Бычий FVG
            if curr['low'] > prev['high']:
                fvg_zones.append({
                    'type': 'bullish',
                    'top': curr['low'],
                    'bottom': prev['high']
                })
            
            # Медвежий FVG
            if curr['high'] < prev['low']:
                fvg_zones.append({
                    'type': 'bearish',
                    'top': prev['low'],
                    'bottom': curr['high']
                })
        
        # Order Blocks (последние свечи перед движением)
        order_blocks = []
        for i in range(len(candles) - 5):
            curr = candles[i]
            prev = candles[i + 1]
            
            # Бычий OB
            if curr['close'] > curr['open'] and curr['close'] > prev['high']:
                order_blocks.append({
                    'type': 'bullish',
                    'top': curr['high'],
                    'bottom': curr['low']
                })
            
            # Медвежий OB
            if curr['close'] < curr['open'] and curr['low'] < prev['low']:
                order_blocks.append({
                    'type': 'bearish',
                    'top': curr['high'],
                    'bottom': curr['low']
                })
        
        return {
            'symbol': symbol,
            'current_price': current_price,
            'change_24h': ticker.get('percentage', 0),
            'volume_24h': ticker.get('baseVolume', 0),
            'swing_high': swing_high,
            'swing_low': swing_low,
            'fvg_zones': fvg_zones[:5],  # Последние 5 зон
            'order_blocks': order_blocks[:5],  # Последние 5 блоков
            'candles': candles[-20:],  # Последние 20 свечей
            'trend': 'bullish' if current_price > (swing_high + swing_low) / 2 else 'bearish'
        }

market_data = MarketData()
