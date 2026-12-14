from app.config.settings import settings
from app.storage.documents import DocumentStore

document_store = DocumentStore(settings.database.path)
