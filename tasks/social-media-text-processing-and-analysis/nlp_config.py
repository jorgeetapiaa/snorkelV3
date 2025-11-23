

# Topic Classification Keywords
TOPIC_KEYWORDS = {
    'Product Feedback': [
        # Positive sentiment words
        'love', 'amazing', 'incredible', 'great', 'good', 'awesome', 'excellent',
        'fantastic', 'wonderful', 'perfect', 'outstanding', 'brilliant',
        # Negative sentiment words  
        'horrible', 'terrible', 'bad', 'awful', 'disappointing', 'worst',
        'poor', 'rubbish', 'garbage', 'trash', 'useless',
        # Product-related words
        'smartphone', 'phone', 'camera', 'battery', 'screen', 'quality',
        'performance', 'feature', 'design', 'spec', 'hardware', 'device'
    ],
    'Customer Service': [
        # Service-related words
        'service', 'support', 'help', 'wait', 'phone', 'response', 'agent',
        'representative', 'assistance', 'hotline', 'contact', 'complaint',
        # Negative experience words
        'frustrating', 'horrible', 'terrible', 'improvement', 'complaint',
        'angry', 'upset', 'disappointed', 'unhappy', 'dissatisfied',
        # Process words
        'waiting', 'queue', 'hold', 'escalate', 'resolve', 'ticket'
    ],
    'Technical Issues': [
        # Problem words
        'update', 'broke', 'login', 'bug', 'error', 'crash', 'broken',
        'issue', 'problem', 'fix', 'not working', 'failed', 'glitch',
        'freeze', 'hang', 'slow', 'lag', 'crashing', 'malfunction',
        # Technical terms
        'software', 'firmware', 'patch', 'version', 'compatibility',
        'installation', 'download', 'upload', 'connection'
    ],
    'Shopping Experience': [
        # Shopping-related words
        'store', 'mall', 'visit', 'buy', 'purchase', 'delivery', 'shipping',
        'shopping', 'experience', 'price', 'cost', 'buying', 'order',
        'online', 'offline', 'retail', 'outlet', 'branch', 'location',
        # Transaction words
        'payment', 'checkout', 'cart', 'refund', 'return', 'exchange',
        'discount', 'offer', 'sale', 'promotion'
    ],
    'General Discussion': [
        # Discussion words
        'think', 'opinion', 'review', 'recommend', 'suggest', 'discuss',
        'question', 'ask', 'wonder', 'consider', 'thought', 'view',
        'experience', 'story', 'share', 'tell', 'talk', 'chat'
    ]
}

# Brand Patterns for Entity Recognition
BRAND_PATTERNS = [
    r'\b(Apple|Microsoft|Samsung|Amazon|Google|Netflix|Starbucks|Tesla|Sony)\b',
    r'\b(iPhone|Windows|Android|Galaxy|MacBook|PlayStation|Xbox|Kindle)\b',
    r'\b(Nike|Adidas|McDonald\'s|Burger King|Coca.?Cola|Pepsi)\b'
]

# Product Patterns
PRODUCT_PATTERNS = [
    r'\b(smartphone|phone|camera|software|app|application|update|game)\b',
    r'\b(battery|screen|display|delivery|support|interface|headphone)\b',
    r'\b(laptop|computer|tablet|watch|console|headset|speaker)\b',
    r'\b(service|support|delivery|shipping|return|warranty)\b'
]

# Location Patterns
LOCATION_PATTERNS = [
    r'\b(Dubai|London|Paris|New York|San Francisco|Tokyo|Berlin|Sydney)\b',
    r'\b(Dubai Mall|Apple Store|Shopping Mall|Mall of the Emirates)\b',
    r'\b(City Centre|Downtown|Central|Airport|Metro|Station)\b'
]

# Feature Patterns
FEATURE_PATTERNS = [
    r'\b(quality|performance|speed|design|experience|service|price|cost)\b',
    r'\b(reliability|durability|efficiency|usability|functionality)\b',
    r'\b(innovation|technology|advanced|modern|cutting.edge)\b'
]

# Positive Sentiment Words (for rule-based sentiment)
POSITIVE_WORDS = [
    'love', 'amazing', 'incredible', 'great', 'good', 'awesome', 'excellent',
    'fantastic', 'wonderful', 'perfect', 'outstanding', 'brilliant', 'superb',
    'marvelous', 'terrific', 'fabulous', 'stellar', 'phenomenal', 'exceptional',
    'satisfied', 'happy', 'pleased', 'delighted', 'impressed', 'recommend'
]

# Negative Sentiment Words (for rule-based sentiment)
NEGATIVE_WORDS = [
    'horrible', 'terrible', 'bad', 'awful', 'disappointing', 'worst', 'poor',
    'rubbish', 'garbage', 'trash', 'useless', 'broken', 'failed', 'crashed',
    'frustrating', 'angry', 'upset', 'disappointed', 'unhappy', 'dissatisfied',
    'hate', 'dislike', 'regret', 'avoid', 'warning', 'complaint'
]

# Emoji Sentiment Mapping
EMOJI_SENTIMENT = {
    'positive': ['😍', '😊', '👍', '🙏', '👏', '🎉', '❤️', '🔥', '⭐', '🏪', '📦', '☕', '🚗', '🎬', '👌', '💯', '✨'],
    'negative': ['😠', '😡', '👎', '💔', '😞', '😤', '💢', '😒', '🙄', '🤬', '😩', '😫'],
    'neutral': ['🤷', '🤔', '😐', '😶', '💭', '📝', '🔍', '⏰']
}