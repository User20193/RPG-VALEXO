import json
import argparse
import sys
import time
from deep_translator import GoogleTranslator
from deep_translator.exceptions import TranslationNotFound, NotValidPayload

# The keys in the JSON that typically contain text that needs translating
TRANSLATE_KEYS = {"name", "description", "title", "text", "dialogue", "tooltip", "label"}

def init_translator():
    # We use Google Translate via deep_translator, translating from auto (usually english) to russian
    return GoogleTranslator(source='auto', target='ru')

def translate_value(translator, value):
    """
    Translates a string. Handles potential exceptions or empty strings.
    """
    if not isinstance(value, str):
        return value
    if not value.strip():
        return value

    try:
        translated = translator.translate(value)
        # Deep translator returns None if it fails to translate sometimes depending on payload
        return translated if translated else value
    except (TranslationNotFound, NotValidPayload, Exception) as e:
        print(f"Warning: Failed to translate '{value[:30]}...'. Error: {e}", file=sys.stderr)
        return value

def process_data(translator, data, path=""):
    """
    Recursively iterate through dictionaries and lists.
    When a key in TRANSLATE_KEYS is found, its string value is translated.
    """
    if isinstance(data, dict):
        new_dict = {}
        for key, value in data.items():
            # If the value is a string and the key is a target for translation
            if isinstance(value, str) and key in TRANSLATE_KEYS:
                print(f"Translating key: {key} -> {value[:30]}...")
                new_dict[key] = translate_value(translator, value)
                # Small sleep to avoid hitting rate limits on Google Translate too quickly
                time.sleep(0.1)
            else:
                new_dict[key] = process_data(translator, value, path + f".{key}")
        return new_dict

    elif isinstance(data, list):
        # Process each item in the list
        return [process_data(translator, item, path + f"[{i}]") for i, item in enumerate(data)]

    else:
        # Primitive types (int, bool, etc) are returned as is
        return data

def main():
    parser = argparse.ArgumentParser(description="Translate text fields in a Soulash JSON file to Russian.")
    parser.add_argument("input_file", help="Path to the JSON file to translate.")
    parser.add_argument("output_file", help="Path to save the translated JSON file.")

    args = parser.parse_args()

    try:
        with open(args.input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error reading {args.input_file}: {e}", file=sys.stderr)
        sys.exit(1)

    print("Initializing translator...")
    translator = init_translator()

    print("Processing JSON structure...")
    translated_data = process_data(translator, data)

    try:
        with open(args.output_file, 'w', encoding='utf-8') as f:
            json.dump(translated_data, f, ensure_ascii=False, indent=4)
        print(f"\nSuccess! Translated file saved to: {args.output_file}")
    except Exception as e:
        print(f"Error writing to {args.output_file}: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
