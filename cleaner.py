#!/usr/bin/env python3
"""
Address-Intel - The Logistics Engine
AI-Powered Parser for Unstructured Nigerian Addresses

Converts messy Nigerian addresses like:
"Behind yellow shop near Shoprite, Ikeja"

Into structured data:
{
    "street": None,
    "landmark": "Behind yellow shop, near Shoprite",
    "area": "Ikeja",
    "lga": "Ikeja",
    "confidence": 0.85
}
"""

import re
import json
from typing import Dict, List, Optional, Tuple
from pathlib import Path


class AddressIntel:
    """
    AI-powered Nigerian address parser
    
    Features:
    - Extract street names (Street, Road, Crescent, etc.)
    - Extract landmarks (near, beside, opposite, behind)
    - Identify LGA/Area from Lagos database
    - Confidence scoring
    - Smart normalization
    """
    
    def __init__(self, database_path: str = 'data/lgas.json'):
        """
        Initialize the address parser
        
        Args:
            database_path: Path to Lagos LGA database
        """
        self.database_path = Path(database_path)
        self.lgas_data = {}
        self.areas_map = {}
        self.keywords_map = {}
        self.load_database()
        
        print("🗺️  Address-Intel initialized")
        print(f"   Database: {len(self.lgas_data)} LGAs/Areas loaded")
    
    def load_database(self):
        """Load the Lagos LGA database"""
        if not self.database_path.exists():
            raise FileNotFoundError(f"Database not found: {self.database_path}")
        
        with open(self.database_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
            # Build lookup maps
            for lga in data.get('lgas', []):
                self.lgas_data[lga['name'].lower()] = lga
                
                # Map keywords to LGA name
                for keyword in lga.get('keywords', []):
                    self.keywords_map[keyword.lower()] = lga['name']
                
                # Map major areas to LGA
                for area in lga.get('major_areas', []):
                    self.areas_map[area.lower()] = lga['name']
    
    def parse_address(self, messy_text: str) -> Dict:
        """
        Parse unstructured Nigerian address into structured data
        
        Args:
            messy_text: Raw address string (e.g., "Behind yellow shop near Shoprite, Ikeja")
            
        Returns:
            Dictionary with extracted components:
            {
                "raw": Original text,
                "street": Street name (if found),
                "landmark": Landmark description,
                "area": Specific area/neighborhood,
                "lga": Local Government Area,
                "postal_code": Postal code (if LGA identified),
                "confidence": Confidence score (0.0-1.0)
            }
            
        Example:
            >>> parser = AddressIntel()
            >>> result = parser.parse_address("Behind yellow shop near Shoprite, Ikeja")
            >>> print(result['lga'])
            "Ikeja"
        """
        # Normalize text
        text = messy_text.strip()
        text_lower = text.lower()
        
        result = {
            "raw": messy_text,
            "street": None,
            "landmark": None,
            "area": None,
            "lga": None,
            "postal_code": None,
            "confidence": 0.0
        }
        
        # Extract street name
        street = self._extract_street(text)
        if street:
            result['street'] = street
            result['confidence'] += 0.3
        
        # Extract landmark
        landmark = self._extract_landmark(text)
        if landmark:
            result['landmark'] = landmark
            result['confidence'] += 0.2
        
        # Identify LGA/Area
        lga, area = self._identify_location(text_lower)
        if lga:
            result['lga'] = lga
            result['confidence'] += 0.4
            
            # Get postal code
            lga_data = self.lgas_data.get(lga.lower())
            if lga_data:
                result['postal_code'] = lga_data.get('postal_code')
        
        if area:
            result['area'] = area
            result['confidence'] += 0.1
        
        # Cap confidence at 1.0
        result['confidence'] = min(result['confidence'], 1.0)
        
        return result
    
    def _extract_street(self, text: str) -> Optional[str]:
        """
        Extract street name from address text
        
        Args:
            text: Address text
            
        Returns:
            Street name or None
        """
        # Common Nigerian street patterns
        street_patterns = [
            r'(\d+[A-Za-z]?\s+[\w\s]+(?:Street|Road|Avenue|Crescent|Close|Drive|Way|Lane))',
            r'([\w\s]+(?:Street|Road|Avenue|Crescent|Close|Drive|Way|Lane))',
            r'(\d+[A-Za-z]?\s+[\w\s]+Rd\.?)',
            r'(\d+[A-Za-z]?\s+[\w\s]+St\.?)'
        ]
        
        for pattern in street_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                street = match.group(1).strip()
                # Clean up
                street = re.sub(r'\s+', ' ', street)
                return street
        
        return None
    
    def _extract_landmark(self, text: str) -> Optional[str]:
        """
        Extract landmark from address text
        
        Args:
            text: Address text
            
        Returns:
            Landmark description or None
        """
        # Landmark indicators
        landmark_patterns = [
            r'(?:near|beside|opposite|behind|after|before|at|by)\s+([\w\s,]+?)(?:,|\.|$)',
            r'([\w\s]+(?:shop|plaza|mall|market|station|bank|hotel|restaurant|church|mosque))',
        ]
        
        landmarks = []
        
        for pattern in landmark_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                landmark = match.group(1).strip()
                if len(landmark) > 3:  # Filter out very short matches
                    landmarks.append(landmark)
        
        if landmarks:
            # Remove duplicates and join
            unique_landmarks = []
            for lm in landmarks:
                if lm not in unique_landmarks:
                    unique_landmarks.append(lm)
            
            return ', '.join(unique_landmarks[:3])  # Limit to 3 landmarks
        
        return None
    
    def _identify_location(self, text_lower: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Identify LGA and Area from address text
        
        Args:
            text_lower: Lowercase address text
            
        Returns:
            Tuple of (LGA name, Area name) or (None, None)
        """
        identified_lga = None
        identified_area = None
        
        # Check direct LGA name match
        for lga_name in self.lgas_data.keys():
            if lga_name in text_lower:
                identified_lga = self.lgas_data[lga_name]['name']
                break
        
        # Check keyword match
        if not identified_lga:
            for keyword, lga_name in self.keywords_map.items():
                if keyword in text_lower:
                    identified_lga = lga_name
                    break
        
        # Check area match
        for area_name, lga_name in self.areas_map.items():
            if area_name in text_lower:
                identified_area = area_name.title()
                if not identified_lga:
                    identified_lga = lga_name
                break
        
        return identified_lga, identified_area
    
    def batch_parse(self, addresses: List[str]) -> List[Dict]:
        """
        Parse multiple addresses at once
        
        Args:
            addresses: List of address strings
            
        Returns:
            List of parsed results
        """
        results = []
        for address in addresses:
            result = self.parse_address(address)
            results.append(result)
        return results
    
    def format_result(self, result: Dict) -> str:
        """
        Format parsed result for display
        
        Args:
            result: Parsed address dictionary
            
        Returns:
            Formatted string
        """
        output = []
        output.append("=" * 70)
        output.append(f"📍 RAW ADDRESS: {result['raw']}")
        output.append("")
        
        if result['street']:
            output.append(f"🛣️  STREET: {result['street']}")
        else:
            output.append(f"🛣️  STREET: Not detected")
        
        if result['landmark']:
            output.append(f"📌 LANDMARK: {result['landmark']}")
        else:
            output.append(f"📌 LANDMARK: None")
        
        if result['area']:
            output.append(f"🏘️  AREA: {result['area']}")
        else:
            output.append(f"🏘️  AREA: Not detected")
        
        if result['lga']:
            output.append(f"🗺️  LGA: {result['lga']}")
        else:
            output.append(f"🗺️  LGA: Not detected")
        
        if result['postal_code']:
            output.append(f"📮 POSTAL CODE: {result['postal_code']}")
        
        confidence_bar = "█" * int(result['confidence'] * 20)
        output.append(f"📊 CONFIDENCE: {result['confidence']:.2%} {confidence_bar}")
        
        output.append("")
        output.append("✅ STRUCTURED DATA:")
        output.append(f"   {{")
        output.append(f"     \"street\": \"{result['street'] or 'N/A'}\",")
        output.append(f"     \"landmark\": \"{result['landmark'] or 'N/A'}\",")
        output.append(f"     \"area\": \"{result['area'] or 'N/A'}\",")
        output.append(f"     \"lga\": \"{result['lga'] or 'N/A'}\",")
        output.append(f"     \"postal_code\": \"{result['postal_code'] or 'N/A'}\"")
        output.append(f"   }}")
        
        output.append("=" * 70)
        
        return '\n'.join(output)


def main():
    """Command-line interface"""
    import sys
    
    print("🗺️  Address-Intel - The Logistics Engine")
    print("=" * 70)
    
    if len(sys.argv) < 2:
        print("\n📖 Usage:")
        print("  python cleaner.py 'address to parse'")
        print("\n💡 Examples:")
        print("  python cleaner.py 'Behind yellow shop near Shoprite, Ikeja'")
        print("  python cleaner.py '15 Allen Avenue, Ikeja, Lagos'")
        print("  python cleaner.py 'Opposite First Bank, Lekki Phase 1'")
        print("  python cleaner.py 'Ajao Estate, near airport'")
        print("\n🔍 Features:")
        print("  • Extract street names (Street, Road, Crescent, etc.)")
        print("  • Identify landmarks (near, beside, opposite, behind)")
        print("  • Detect LGA/Area (20 Lagos LGAs + 85 areas)")
        print("  • Confidence scoring (0-100%)")
        return
    
    # Get address from command line
    address = ' '.join(sys.argv[1:])
    
    # Initialize parser
    try:
        parser = AddressIntel()
    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("Make sure data/lgas.json is in the same directory.")
        return
    
    print(f"\n🔍 Parsing address...")
    print("=" * 70)
    
    # Parse address
    result = parser.parse_address(address)
    
    # Print formatted result
    print()
    print(parser.format_result(result))
    
    # Recommendations
    if result['confidence'] < 0.5:
        print("\n⚠️  LOW CONFIDENCE DETECTED")
        print("   Recommendations:")
        if not result['street']:
            print("   • Add street name (e.g., '15 Allen Avenue')")
        if not result['lga']:
            print("   • Add area/LGA (e.g., 'Ikeja', 'Lekki')")
        if not result['landmark']:
            print("   • Add landmark (e.g., 'near Shoprite')")
    
    print("\n" + "=" * 70)
    print("🗺️  Address-Intel - Turning messy addresses into valid shipping data")


if __name__ == '__main__':
    main()
