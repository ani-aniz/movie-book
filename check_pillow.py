try:
    import PIL
    print('PIL OK', getattr(PIL, '__version__', 'unknown'))
except Exception as e:
    print('PIL import failed:', repr(e))
