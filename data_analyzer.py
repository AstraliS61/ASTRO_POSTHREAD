import pandas as pd
from config import HASHTAGS
import logging

logger = logging.getLogger(__name__)

def analyze_posts(posts):
    try:
        if not posts:
            return {}
            
        df = pd.DataFrame(posts)
        df['engagement'] = (df['likes'] * 0.6) + (df['comments'] * 0.4)
        
        hashtag_analysis = {}
        for tag in HASHTAGS:
            tag_posts = df[df['hashtags'].apply(lambda x: tag in x)]
            if not tag_posts.empty:
                hashtag_analysis[tag] = {
                    "count": len(tag_posts),
                    "avg_likes": tag_posts['likes'].mean(),
                    "max_engagement": tag_posts['engagement'].max()
                }
        
        df['text_length'] = df['text'].apply(len)
        length_correlation = df[['text_length', 'likes', 'comments']].corr()
        
        return {
            "top_posts": df.nlargest(5, 'engagement').to_dict('records'),
            "hashtag_analysis": hashtag_analysis,
            "length_correlation": length_correlation.to_dict(),
            "stats": {
                "total_posts": len(df),
                "avg_likes": df['likes'].mean(),
                "avg_comments": df['comments'].mean()
            }
        }
    except Exception as e:
        logger.error(f"Ошибка анализа: {e}")
        return {}