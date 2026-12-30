"""Synthetic noise + telephony conditioning smoke test; no ASR accuracy is claimed in mock mode."""
import array, math, random
from backend.audio_utils import pcm16_mono,resample_pcm16,vad_active

def test_synthetic_noisy_phone_audio_conditioning():
    random.seed(4); rate=48000
    # short 440 Hz speech-like test tone with deterministic background noise
    signal=array.array('h',(int(1900*math.sin(2*math.pi*440*i/rate)+random.gauss(0,240)) for i in range(rate//3)))
    stereo=array.array('h')
    for v in signal: stereo.extend((v,v//2))
    mono=pcm16_mono(stereo.tobytes(),2)
    phone=resample_pcm16(mono,rate,16000)
    assert len(phone)==round((rate//3)*16000/rate)*2
    assert vad_active(phone)
    silence=array.array('h',[0]*1600).tobytes()
    assert not vad_active(silence)
