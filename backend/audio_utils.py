"""Small telephony audio helpers for mono PCM signals; kept dependency-free."""
import array, math, io, wave

def pcm16_mono(samples: bytes, channels: int = 1) -> bytes:
    values=array.array('h'); values.frombytes(samples[:len(samples)//2*2])
    if channels<=1: return values.tobytes()
    mono=array.array('h')
    for i in range(0,len(values)-channels+1,channels): mono.append(round(sum(values[i:i+channels])/channels))
    return mono.tobytes()

def resample_pcm16(samples: bytes, src_rate: int, dst_rate: int) -> bytes:
    """Linear interpolation to 8/16 kHz-compatible mono PCM."""
    if src_rate<=0 or dst_rate<=0: raise ValueError('sample rates must be positive')
    x=array.array('h'); x.frombytes(samples[:len(samples)//2*2])
    if not x or src_rate==dst_rate: return x.tobytes()
    count=max(1,round(len(x)*dst_rate/src_rate)); y=array.array('h')
    for j in range(count):
        pos=j*src_rate/dst_rate; lo=min(int(pos),len(x)-1); hi=min(lo+1,len(x)-1); frac=pos-lo
        y.append(max(-32768,min(32767,round(x[lo]*(1-frac)+x[hi]*frac))))
    return y.tobytes()

def vad_active(samples: bytes, threshold: int = 450) -> bool:
    x=array.array('h'); x.frombytes(samples[:len(samples)//2*2])
    if not x: return False
    rms=math.sqrt(sum(v*v for v in x)/len(x))
    return rms>=threshold

def pcm16_wav(samples: bytes, sample_rate: int = 16000, channels: int = 1) -> bytes:
    mono=pcm16_mono(samples,channels)
    buffer=io.BytesIO()
    with wave.open(buffer,'wb') as wav:
        wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(sample_rate); wav.writeframes(mono)
    return buffer.getvalue()
