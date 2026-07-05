use std::{fs, path::PathBuf};

use serde::{Deserialize, Serialize};
use tauri::{Manager, Runtime};

use crate::AppError;

const LEGACY_CODEX_COMMAND: &str = "codex exec --skip-git-repo-check -";
const DEFAULT_CODEX_COMMAND: &str = concat!(
    "codex exec --skip-git-repo-check --ignore-rules --ignore-user-config ",
    "--ephemeral --sandbox read-only --cd /tmp -"
);

#[derive(Debug, Clone, Serialize, Deserialize)]
pub(crate) struct AppConfig {
    #[serde(default = "default_answer_backend")]
    pub(crate) answer_backend: String,
    pub(crate) codex_command: String,
    pub(crate) timeout_seconds: u16,
    pub(crate) chroma_path: String,
    pub(crate) embedding_model: String,
    #[serde(default = "default_openai_model")]
    pub(crate) openai_model: String,
    #[serde(default = "default_openai_api_key_env")]
    pub(crate) openai_api_key_env: String,
    #[serde(default = "default_langsmith_tracing")]
    pub(crate) langsmith_tracing: bool,
    #[serde(default = "default_langsmith_project")]
    pub(crate) langsmith_project: String,
    #[serde(default = "default_langsmith_api_key_env")]
    pub(crate) langsmith_api_key_env: String,
    #[serde(default = "default_langsmith_endpoint")]
    pub(crate) langsmith_endpoint: String,
    pub(crate) sidecar_url: String,
}

impl Default for AppConfig {
    fn default() -> Self {
        Self {
            answer_backend: default_answer_backend(),
            codex_command: default_codex_command(),
            timeout_seconds: 120,
            chroma_path: "data/chroma_db".to_owned(),
            embedding_model: "sentence-transformers/all-MiniLM-L6-v2".to_owned(),
            openai_model: default_openai_model(),
            openai_api_key_env: default_openai_api_key_env(),
            langsmith_tracing: default_langsmith_tracing(),
            langsmith_project: default_langsmith_project(),
            langsmith_api_key_env: default_langsmith_api_key_env(),
            langsmith_endpoint: default_langsmith_endpoint(),
            sidecar_url: "http://127.0.0.1:8765".to_owned(),
        }
    }
}

pub(crate) fn read_config<R: Runtime>(app: &tauri::AppHandle<R>) -> Result<AppConfig, AppError> {
    let path = config_path(app)?;
    if !path.exists() {
        return Ok(AppConfig::default());
    }
    let payload = fs::read(path).map_err(|error| AppError::ReadConfig(error.to_string()))?;
    let mut config: AppConfig = serde_json::from_slice(&payload)
        .map_err(|error| AppError::ReadConfig(error.to_string()))?;
    if config.codex_command.trim() == LEGACY_CODEX_COMMAND {
        config.codex_command = default_codex_command();
    }
    Ok(config)
}

pub(crate) fn write_config<R: Runtime>(
    app: &tauri::AppHandle<R>,
    config: &AppConfig,
) -> Result<(), AppError> {
    let path = config_path(app)?;
    let parent = path
        .parent()
        .ok_or_else(|| AppError::WriteConfig("config path has no parent".to_owned()))?;
    fs::create_dir_all(parent).map_err(|error| AppError::WriteConfig(error.to_string()))?;
    let payload = serde_json::to_vec_pretty(config)
        .map_err(|error| AppError::WriteConfig(error.to_string()))?;
    fs::write(path, payload).map_err(|error| AppError::WriteConfig(error.to_string()))?;
    Ok(())
}

fn config_path<R: Runtime>(app: &tauri::AppHandle<R>) -> Result<PathBuf, AppError> {
    let dir = app
        .path()
        .app_config_dir()
        .map_err(|error| AppError::AppConfigDir(error.to_string()))?;
    Ok(dir.join("config.json"))
}

fn default_answer_backend() -> String {
    "codex_cli".to_owned()
}

fn default_codex_command() -> String {
    DEFAULT_CODEX_COMMAND.to_owned()
}

fn default_openai_model() -> String {
    "gpt-5.5".to_owned()
}

fn default_openai_api_key_env() -> String {
    "OPENAI_API_KEY".to_owned()
}

fn default_langsmith_tracing() -> bool {
    true
}

fn default_langsmith_project() -> String {
    "local-codex-rag-desktop".to_owned()
}

fn default_langsmith_api_key_env() -> String {
    "LANGSMITH_API_KEY".to_owned()
}

fn default_langsmith_endpoint() -> String {
    "https://api.smith.langchain.com".to_owned()
}
