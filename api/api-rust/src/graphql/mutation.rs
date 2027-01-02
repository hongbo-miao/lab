use async_graphql::{Context, Object, SimpleObject, Upload};
use serde::Serialize;
use sqlx::PgPool;
use utoipa::ToSchema;

use crate::shared::database::utils::execute_database_graphql::execute_database_graphql;
use crate::shared::image::utils::classify_image::classify_image;

#[derive(SimpleObject, ToSchema)]
pub struct UpdateResponse {
    pub value: String,
}

#[derive(SimpleObject, Serialize, ToSchema)]
pub struct ClassificationResponse {
    pub class_name: String,
    pub confidence: f64,
}

pub struct Mutation;

#[Object]
impl Mutation {
    async fn update_something(&self, new_value: String) -> UpdateResponse {
        UpdateResponse {
            value: format!("Updated with: {}", new_value),
        }
    }

    async fn classify_image(
        &self,
        ctx: &Context<'_>,
        image: Upload,
    ) -> Result<ClassificationResponse, String> {
        let upload_value = image.value(ctx).map_err(|error| error.to_string())?;
        // Inference is CPU-bound, so keep it off the async worker threads
        let (class_name, confidence) =
            tokio::task::spawn_blocking(move || classify_image(upload_value.into_read()))
                .await
                .map_err(|error| format!("Failed to run classification task: {}", error))??;

        Ok(ClassificationResponse {
            class_name,
            confidence,
        })
    }

    async fn database(
        &self,
        ctx: &Context<'_>,
        query: String,
        variables: Option<serde_json::Value>,
        operation_name: Option<String>,
    ) -> Result<serde_json::Value, String> {
        let pool = ctx
            .data::<PgPool>()
            .map_err(|error| format!("Failed to get database pool: {error:?}"))?;

        execute_database_graphql(pool, query, variables, operation_name).await
    }
}
