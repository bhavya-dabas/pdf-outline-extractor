"""
Lightweight heading classifier using simple ML approach
"""

import pickle
import os
from typing import List, Dict, Any
import numpy as np

class HeadingClassifier:
    """Simple rule-based + lightweight ML classifier for headings."""
    
    def __init__(self):
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load pre-trained model or use rule-based fallback."""
        model_path = "models/heading_classifier.pkl"
        
        if os.path.exists(model_path):
            try:
                with open(model_path, 'rb') as f:
                    self.model = pickle.load(f)
            except Exception:
                self.model = None
    
    def predict_confidence(self, features: List[float]) -> float:
        """Predict heading confidence score."""
        
        if self.model is not None:
            try:
                # Use trained model if available
                prob = self.model.predict_proba([features])[0][1]  # Probability of being a heading
                return float(prob)
            except Exception:
                pass
        
        # Fallback to rule-based scoring
        return self._rule_based_score(features)
    
    def _rule_based_score(self, features: List[float]) -> float:
        """Rule-based heading scoring."""
        
        font_ratio = features[0]  # Relative font size
        is_bold = features[1]     # Bold flag
        is_italic = features[2]   # Italic flag
        length_norm = features[3] # Normalized length
        cap_ratio = features[4]   # Capitalization ratio
        is_title_case = features[5] # Title case
        
        score = 0.0
        
        # Font size is most important indicator
        if font_ratio > 1.2:
            score += 0.4
        elif font_ratio > 1.1:
            score += 0.3
        elif font_ratio > 1.05:
            score += 0.2
        
        # Bold text more likely to be heading
        if is_bold > 0.5:
            score += 0.3
        
        # Title case indicates heading
        if is_title_case > 0.5:
            score += 0.2
        
        # High capitalization ratio
        if cap_ratio > 0.5:
            score += 0.15
        
        # Reasonable length for headings
        if 0.05 < length_norm < 0.5:  # Between 5-50 chars roughly
            score += 0.1
        
        # Penalty for very long text (unlikely to be heading)
        if length_norm > 0.8:
            score -= 0.3
        
        return min(1.0, max(0.0, score))

# Create a simple trained model using common patterns
def create_simple_model():
    """Create a basic trained model for better accuracy."""
    from sklearn.ensemble import GradientBoostingClassifier
    import numpy as np
    
    # Synthetic training data based on common PDF patterns
    # Features: [font_ratio, is_bold, is_italic, length_norm, cap_ratio, is_title_case, y_position]
    
    # Positive examples (headings)
    headings = np.array([
        [1.5, 1.0, 0.0, 0.15, 0.2, 1.0, 0.9],  # Large bold title
        [1.3, 1.0, 0.0, 0.25, 0.3, 1.0, 0.7],  # Section header
        [1.2, 0.0, 0.0, 0.20, 0.4, 1.0, 0.5],  # Subsection
        [1.4, 1.0, 0.0, 0.18, 0.8, 0.0, 0.8],  # ALL CAPS heading
        [1.25, 0.0, 1.0, 0.22, 0.1, 1.0, 0.6], # Italic heading
    ])
    
    # Negative examples (body text)
    body_text = np.array([
        [1.0, 0.0, 0.0, 0.8, 0.05, 0.0, 0.4],  # Regular paragraph
        [1.0, 0.0, 0.0, 0.9, 0.03, 0.0, 0.3],  # Long sentence
        [0.9, 0.0, 1.0, 0.7, 0.02, 0.0, 0.2],  # Small italic text
        [1.1, 1.0, 0.0, 0.95, 0.04, 0.0, 0.1], # Bold body text
        [1.0, 0.0, 0.0, 0.6, 0.08, 0.0, 0.35], # Normal text
    ])
    
    # Combine and create labels
    X = np.vstack([headings, body_text])
    y = np.array([1] * len(headings) + [0] * len(body_text))
    
    # Train simple model
    model = GradientBoostingClassifier(n_estimators=10, max_depth=3, random_state=42)
    model.fit(X, y)
    
    return model

# Initialize and save model during build
if __name__ == "__main__":
    os.makedirs("models", exist_ok=True)
    model = create_simple_model()
    
    with open("models/heading_classifier.pkl", "wb") as f:
        pickle.dump(model, f)
    
    print("Simple heading classifier model created and saved.")
