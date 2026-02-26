try:
    import qrcode
    print('qrcode OK', getattr(qrcode, '__version__', 'unknown'))
except Exception as e:
    print('qrcode import failed:', repr(e))
