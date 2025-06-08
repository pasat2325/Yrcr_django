from django.http import StreamingHttpResponse
def stream_response(text):
    def generate():
        yield text
    return StreamingHttpResponse(generate(), content_type="text/plain")