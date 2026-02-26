from app import app
import io, base64
try:
    import qrcode
except Exception:
    qrcode = None

with app.app_context():
    if not qrcode:
        print('qrcode module not available (None)')
    else:
        try:
            txt = 'Test QR Generation'
            img = qrcode.make(txt)
            buf = io.BytesIO()
            img.save(buf, format='PNG')
            buf.seek(0)
            b64 = base64.b64encode(buf.read()).decode('ascii')
            print('QR ok, base64 length=', len(b64))
        except Exception as e:
            import traceback
            traceback.print_exc()
            print('generation failed:', e)
