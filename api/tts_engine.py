"""
Supertonic TTS Engine - Python implementation
Ported from JavaScript implementation
"""
import numpy as np
import onnxruntime as ort
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import struct
import io


class UnicodeProcessor:
    """Process text using unicode indexer"""
    
    def __init__(self, indexer: List):
        """
        Initialize with an indexer array.
        
        Args:
            indexer: List mapping unicode values to indices (array-based lookup)
        """
        self.indexer = indexer
    
    def __call__(self, text_list: List[str], lang: Optional[str] = None) -> Dict:
        """Process text list into IDs and masks"""
        processed_texts = [preprocess_text(t, lang) for t in text_list]
        text_ids_lengths = [len(t) for t in processed_texts]
        max_len = max(text_ids_lengths)
        
        text_ids = []
        unsupported_chars = set()
        
        for i, processed_text in enumerate(processed_texts):
            row = [0] * max_len
            unicode_vals = [ord(char) for char in processed_text]
            
            for j, unicode_val in enumerate(unicode_vals):
                # Get index from the indexer array using unicode value as index
                # Handle out of bounds and invalid values
                try:
                    if unicode_val < len(self.indexer):
                        index_value = self.indexer[unicode_val]
                    else:
                        index_value = -1
                except (IndexError, TypeError):
                    index_value = -1
                
                # Check if character is supported (not -1, None, or undefined)
                if index_value is None or index_value == -1:
                    unsupported_chars.add(processed_text[j])
                    row[j] = 0  # Use 0 as fallback
                else:
                    row[j] = index_value
            
            text_ids.append(row)
        
        text_mask = get_text_mask(text_ids_lengths, max_len)
        
        return {
            'text_ids': np.array(text_ids, dtype=np.int64),
            'text_mask': np.array(text_mask, dtype=np.float32),
            'unsupported_chars': list(unsupported_chars)
        }


AVAILABLE_LANGS = ["en", "ko", "es", "pt", "fr"]


def preprocess_text(text: str, lang: Optional[str] = None) -> str:
    """Preprocess text for TTS"""
    # Normalize unicode
    import unicodedata
    text = unicodedata.normalize('NFKD', text)
    
    # Remove emojis
    emoji_pattern = re.compile(
        "[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF"
        "\U0001F700-\U0001F77F\U0001F780-\U0001F7FF\U0001F800-\U0001F8FF"
        "\U0001F900-\U0001F9FF\U0001FA00-\U0001FA6F\U0001FA70-\U0001FAFF"
        "\U00002600-\U000026FF\U00002700-\U000027BF\U0001F1E6-\U0001F1FF]+",
        flags=re.UNICODE
    )
    text = emoji_pattern.sub('', text)
    
    # Replace various characters
    replacements = {
        "–": "-", "‑": "-", "—": "-", "_": " ",
        "\u201C": '"', "\u201D": '"', "\u2018": "'", "\u2019": "'",
        "´": "'", "`": "'", "[": " ", "]": " ", "|": " ",
        "/": " ", "#": " ", "→": " ", "←": " ",
    }
    
    for old, new in replacements.items():
        text = text.replace(old, new)
    
    # Remove special symbols
    text = re.sub(r'[♥☆♡©\\]', '', text)
    
    # Replace expressions
    expr_replacements = {
        "@": " at ",
        "e.g.,": "for example,",
        "i.e.,": "that is,",
    }
    
    for old, new in expr_replacements.items():
        text = text.replace(old, new)
    
    # Fix spacing around punctuation
    text = re.sub(r' ,', ',', text)
    text = re.sub(r' \.', '.', text)
    text = re.sub(r' !', '!', text)
    text = re.sub(r' \?', '?', text)
    text = re.sub(r' ;', ';', text)
    text = re.sub(r' :', ':', text)
    text = re.sub(r" '", "'", text)
    
    # Remove duplicate quotes
    while '""' in text:
        text = text.replace('""', '"')
    while "''" in text:
        text = text.replace("''", "'")
    while '``' in text:
        text = text.replace('``', '`')
    
    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Add period if needed
    if not re.search(r'[.!?;:,\'")\]\}…。」』】〉》›»]$', text):
        text += "."
    
    # Add language tags
    if lang is not None:
        if lang not in AVAILABLE_LANGS:
            raise ValueError(f"Invalid language: {lang}")
        text = f"<{lang}>{text}</{lang}>"
    else:
        text = f"<na>{text}</na>"
    
    return text


def get_text_mask(lengths: List[int], max_len: int) -> List[List[List[float]]]:
    """Generate text mask from lengths"""
    mask = []
    for length in lengths:
        row = [1.0 if j < length else 0.0 for j in range(max_len)]
        mask.append([row])
    return mask


def get_latent_mask(wav_lengths: List[int], cfgs: Dict) -> np.ndarray:
    """Generate latent mask from wav lengths"""
    base_chunk_size = cfgs['ae']['base_chunk_size']
    chunk_compress_factor = cfgs['ttl']['chunk_compress_factor']
    latent_size = base_chunk_size * chunk_compress_factor
    
    latent_lengths = [
        (wav_len + latent_size - 1) // latent_size
        for wav_len in wav_lengths
    ]
    
    max_len = max(latent_lengths)
    mask = []
    for length in latent_lengths:
        row = [1.0 if j < length else 0.0 for j in range(max_len)]
        mask.append([row])
    
    return np.array(mask, dtype=np.float32)


def sample_noisy_latent(duration: List[List[List[float]]], cfgs: Dict) -> Tuple[np.ndarray, np.ndarray]:
    """Sample noisy latent representation"""
    sample_rate = cfgs['ae']['sample_rate']
    base_chunk_size = cfgs['ae']['base_chunk_size']
    chunk_compress_factor = cfgs['ttl']['chunk_compress_factor']
    ldim = cfgs['ttl']['latent_dim']
    
    wav_len_max = max(d[0][0] for d in duration) * sample_rate
    wav_lengths = [int(d[0][0] * sample_rate) for d in duration]
    chunk_size = base_chunk_size * chunk_compress_factor
    latent_len = int((wav_len_max + chunk_size - 1) // chunk_size)
    latent_dim = ldim * chunk_compress_factor
    
    bsz = len(duration)
    
    # Generate random normal noise
    noisy_latent = np.random.randn(bsz, latent_dim, latent_len).astype(np.float32)
    
    # Apply mask
    latent_mask = get_latent_mask(wav_lengths, cfgs)
    
    for b in range(bsz):
        for d in range(latent_dim):
            for t in range(latent_len):
                noisy_latent[b, d, t] *= latent_mask[b, 0, t]
    
    return noisy_latent, latent_mask


def write_wav_file(audio_data: np.ndarray, sample_rate: int) -> bytes:
    """Write audio data to WAV format bytes"""
    num_channels = 1
    bits_per_sample = 16
    byte_rate = sample_rate * num_channels * bits_per_sample // 8
    block_align = num_channels * bits_per_sample // 8
    data_size = len(audio_data) * bits_per_sample // 8
    
    # Create WAV file in memory
    wav_buffer = io.BytesIO()
    
    # RIFF header
    wav_buffer.write(b'RIFF')
    wav_buffer.write(struct.pack('<I', 36 + data_size))
    wav_buffer.write(b'WAVE')
    
    # fmt chunk
    wav_buffer.write(b'fmt ')
    wav_buffer.write(struct.pack('<I', 16))  # Chunk size
    wav_buffer.write(struct.pack('<H', 1))   # PCM
    wav_buffer.write(struct.pack('<H', num_channels))
    wav_buffer.write(struct.pack('<I', sample_rate))
    wav_buffer.write(struct.pack('<I', byte_rate))
    wav_buffer.write(struct.pack('<H', block_align))
    wav_buffer.write(struct.pack('<H', bits_per_sample))
    
    # data chunk
    wav_buffer.write(b'data')
    wav_buffer.write(struct.pack('<I', data_size))
    
    # Write audio data
    for sample in audio_data:
        sample = np.clip(sample, -1.0, 1.0)
        int_sample = int(sample * 32767)
        wav_buffer.write(struct.pack('<h', int_sample))
    
    return wav_buffer.getvalue()


def chunk_text(text: str, max_len: int = 300, lang: str = "en") -> List[str]:
    """Chunk text into smaller pieces based on sentence boundaries"""
    if lang == "ko":
        max_len = 120
    
    # Split by paragraph
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n+', text.strip()) if p.strip()]
    
    chunks = []
    
    for paragraph in paragraphs:
        # Split by sentence boundaries
        # Exclude common abbreviations
        sentences = re.split(
            r'(?<!Mr\.)(?<!Mrs\.)(?<!Ms\.)(?<!Dr\.)(?<!Prof\.)(?<!Sr\.)(?<!Jr\.)'
            r'(?<!Ph\.D\.)(?<!etc\.)(?<!e\.g\.)(?<!i\.e\.)(?<!vs\.)(?<!Inc\.)'
            r'(?<!Ltd\.)(?<!Co\.)(?<!Corp\.)(?<!St\.)(?<!Ave\.)(?<!Blvd\.)'
            r'(?<!\b[A-Z]\.)(?<=[.!?])\s+',
            paragraph
        )
        
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) + 1 <= max_len:
                current_chunk += (" " if current_chunk else "") + sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk.strip())
    
    return chunks


class SupertonicTTS:
    """Supertonic Text-to-Speech Engine"""
    
    def __init__(self, assets_path: str = "assets/onnx"):
        self.assets_path = Path(assets_path)
        self.models = {}
        self.cfgs = None
        self.text_processor = None
        self.voice_embeddings = {}
        
    def load_models(self, execution_provider: str = "CPUExecutionProvider"):
        """Load ONNX models"""
        print("Loading configuration...")
        with open(self.assets_path / "tts.json", 'r') as f:
            self.cfgs = json.load(f)
        
        print("Loading unicode indexer...")
        with open(self.assets_path / "unicode_indexer.json", 'r') as f:
            unicode_indexer = json.load(f)
        
        self.text_processor = UnicodeProcessor(unicode_indexer)
        
        # Set execution provider
        providers = [execution_provider]
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        
        # Load models
        print(f"Loading models with {execution_provider}...")
        model_files = {
            'dpOrt': 'duration_predictor.onnx',
            'textEncOrt': 'text_encoder.onnx',
            'vectorEstOrt': 'vector_estimator.onnx',
            'vocoderOrt': 'vocoder.onnx'
        }
        
        for key, filename in model_files.items():
            print(f"  Loading {filename}...")
            self.models[key] = ort.InferenceSession(
                str(self.assets_path / filename),
                sess_options=sess_options,
                providers=providers
            )
        
        print("Models loaded successfully!")
    
    def load_voice_embedding(self, voice: str) -> Dict[str, np.ndarray]:
        """Load pre-extracted voice embeddings"""
        if voice in self.voice_embeddings:
            return self.voice_embeddings[voice]
        
        voice_path = self.assets_path.parent / "voice_styles" / f"{voice}.json"
        
        with open(voice_path, 'r') as f:
            embedding_data = json.load(f)
        
        # Convert to numpy arrays
        style_ttl = np.array(embedding_data['style_ttl']['data'], dtype=np.float32)
        style_dp = np.array(embedding_data['style_dp']['data'], dtype=np.float32)
        
        # Reshape if needed
        if 'dims' in embedding_data['style_ttl']:
            style_ttl = style_ttl.reshape(embedding_data['style_ttl']['dims'])
        if 'dims' in embedding_data['style_dp']:
            style_dp = style_dp.reshape(embedding_data['style_dp']['dims'])
        
        embeddings = {
            'style_ttl': style_ttl,
            'style_dp': style_dp
        }
        
        self.voice_embeddings[voice] = embeddings
        return embeddings
    
    def synthesize(
        self,
        text: str,
        voice: str = "M3",
        lang: str = "en",
        total_steps: int = 5,
        speed: float = 1.0
    ) -> Tuple[np.ndarray, int]:
        """
        Synthesize speech from text
        
        Args:
            text: Input text
            voice: Voice ID (M1-M5, F1-F5)
            lang: Language code (en, ko, es, pt, fr)
            total_steps: Number of denoising steps (2-16)
            speed: Speech speed multiplier (0.8-1.3)
        
        Returns:
            Tuple of (audio_data, sample_rate)
        """
        # Load voice embeddings
        embeddings = self.load_voice_embedding(voice)
        style_ttl = embeddings['style_ttl']
        style_dp = embeddings['style_dp']
        
        # Process text
        text_list = [text]
        bsz = 1
        assert self.cfgs is not None, "Configuration not loaded"
        sample_rate = self.cfgs['ae']['sample_rate']
        
        # Convert speed to duration factor
        duration_factor = 1.0 / (speed + 0.05)
        
        # Step 1: Process text
        assert self.text_processor is not None, "Text processor not initialized"
        processed = self.text_processor(text_list, lang)
        text_ids = processed['text_ids']
        text_mask = processed['text_mask']
        
        if processed['unsupported_chars']:
            raise ValueError(f"Unsupported characters: {processed['unsupported_chars']}")
        
        # Step 2: Estimate duration
        dp_result = self.models['dpOrt'].run(
            None,
            {
                'text_ids': text_ids,
                'style_dp': style_dp,
                'text_mask': text_mask
            }
        )
        
        duration = dp_result[0] * duration_factor
        duration_reshaped = [[[duration[0]]]]
        
        # Step 3: Encode text
        text_enc_result = self.models['textEncOrt'].run(
            None,
            {
                'text_ids': text_ids,
                'style_ttl': style_ttl,
                'text_mask': text_mask
            }
        )
        
        text_emb = text_enc_result[0]
        
        # Step 4: Denoising
        noisy_latent, latent_mask = sample_noisy_latent(duration_reshaped, self.cfgs)
        
        total_step_array = np.array([total_steps] * bsz, dtype=np.float32)
        
        for step in range(total_steps):
            current_step_array = np.array([step] * bsz, dtype=np.float32)
            
            vector_est_result = self.models['vectorEstOrt'].run(
                None,
                {
                    'noisy_latent': noisy_latent,
                    'text_emb': text_emb,
                    'style_ttl': style_ttl,
                    'text_mask': text_mask,
                    'latent_mask': latent_mask,
                    'total_step': total_step_array,
                    'current_step': current_step_array
                }
            )
            
            noisy_latent = vector_est_result[0]
        
        # Step 5: Generate waveform
        vocoder_result = self.models['vocoderOrt'].run(
            None,
            {'latent': noisy_latent}
        )
        
        wav_batch = vocoder_result[0][0]  # Get first batch
        wav_len = int(sample_rate * duration[0])
        audio_data = wav_batch[:wav_len]
        
        return audio_data, sample_rate
    
    def synthesize_chunked(
        self,
        text: str,
        voice: str = "M3",
        lang: str = "en",
        total_steps: int = 5,
        speed: float = 1.0
    ) -> Tuple[List[Tuple[np.ndarray, int]], float]:
        """
        Synthesize speech with text chunking for long texts
        
        Returns:
            Tuple of (list of (audio_data, sample_rate) chunks, total_duration)
        """
        chunks = chunk_text(text, lang=lang)
        audio_chunks = []
        total_duration = 0.0
        
        for chunk in chunks:
            audio_data, sample_rate = self.synthesize(
                chunk, voice, lang, total_steps, speed
            )
            duration = len(audio_data) / sample_rate
            audio_chunks.append((audio_data, sample_rate))
            total_duration += duration
        
        return audio_chunks, total_duration
