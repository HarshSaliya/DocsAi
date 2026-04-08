from qdrant_client import models
from app.core.config import COLLECTION_NAME


class ExcelFilter:

    def __init__(self):
        self.collection_name = COLLECTION_NAME

    def must_filter(self, city_name, color_name):
        return models.Filter(
            must=[
                models.FieldCondition(key="city", match=models.MatchValue(value=city_name)),
                models.FieldCondition(key="color", match=models.MatchValue(value=color_name)),
            ]
        )

    
    # def should_filter(self):
    #     client.scroll(
    #     collection_name=self.collection_name,
    #     scroll_filter=models.Filter(
    #         should=[
    #             models.FieldCondition(
    #                 key="city",
    #                 match=models.MatchValue(value="London"),
    #             ),
    #             models.FieldCondition(
    #                 key="color",
    #                 match=models.MatchValue(value="red"),
    #             ),
    #         ]
    #     ),
    # )