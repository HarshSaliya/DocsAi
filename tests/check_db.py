from app.rag_pipeline import RagPipeline

if __name__ == "__main__":
    pipeline = RagPipeline()

    # one time test
    results = pipeline.vector_store.client.query_points(
        collection_name="cricket_laws_BIIA",
        query=pipeline.vector_store.embedder.encoder(["When can a team enforce the follow-on in cricket?"])[0].tolist(),
        limit=5,
        with_payload=True
    ).points

    for r in results:
        print(f"Score: {r.score:.4f} | {r.payload['text'][:200]}")