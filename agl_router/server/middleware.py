from fastapi import FastAPI, Request
from starlette.responses import Response


def register_middleware(app: FastAPI):
    """
    Register logging / auth / error-handling middleware.
    Extend this as needed.
    """

    @app.middleware("http")
    async def logging_middleware(request: Request, call_next):
        # Basic request logging placeholder
        response = await call_next(request)
        return response

    @app.middleware("http")
    async def error_handling_middleware(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as e:
            # Minimal error wrapper; customize later
            return Response(
                content=f'{{"error": "{str(e)}"}}',
                status_code=500,
                media_type="application/json"
            )
