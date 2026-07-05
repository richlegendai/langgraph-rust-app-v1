use std::{
    fs,
    path::PathBuf,
    sync::{Arc, Mutex},
};

use serde::{Deserialize, Serialize};
use tauri::{Manager, Runtime};
use tauri_plugin_shell::{process::CommandChild, ShellExt};
use thiserror::Error;

#[derive(Debug, Error)]
enum AppError {
    #[error("failed to resolve app config directory: {0}")]
    AppConfigDir(String),
    #[error("failed to read config: {0}")]
    ReadConfig(String),
    #[error("failed to write config: {0}")]
    WriteConfig(String),
    #[error("sidecar request failed: {0}")]
    SidecarRequest(String),
    #[error("sidecar process failed: {0}")]
    SidecarProcess(String),
    #[error("sidecar state lock failed")]
    SidecarStateLock,
}

impl From<AppError> for String {
    fn from(value: AppError) -> Self {
        value.to_string()
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct AppConfig {
    codex_command: String,
    timeout_seconds: u16,
    chroma_path: String,
    embedding_model: String,
    sidecar_url: String,
}

impl Default for AppConfig {
    fn default() -> Self {
        Self {
            codex_command: "codex exec --skip-git-repo-check -".to_owned(),
            timeout_seconds: 120,
            chroma_path: "data/chroma_db".to_owned(),
            embedding_model: "sentence-transformers/all-MiniLM-L6-v2".to_owned(),
            sidecar_url: "http://127.0.0.1:8765".to_owned(),
        }
    }
}

#[derive(Debug, Clone, Serialize)]
struct SidecarStatus {
    online: bool,
    detail: String,
}

#[derive(Debug, Deserialize)]
struct HealthResponse {
    ok: bool,
    service: String,
}

#[derive(Default)]
struct SidecarState {
    child: Arc<Mutex<Option<CommandChild>>>,
}

#[tauri::command]
fn read_app_config<R: Runtime>(app: tauri::AppHandle<R>) -> Result<AppConfig, String> {
    read_config(&app).map_err(String::from)
}

#[tauri::command]
fn save_app_config<R: Runtime>(app: tauri::AppHandle<R>, config: AppConfig) -> Result<(), String> {
    let path = config_path(&app).map_err(String::from)?;
    let parent = path
        .parent()
        .ok_or_else(|| AppError::WriteConfig("config path has no parent".to_owned()))?;
    fs::create_dir_all(parent).map_err(|error| AppError::WriteConfig(error.to_string()))?;
    let payload = serde_json::to_vec_pretty(&config)
        .map_err(|error| AppError::WriteConfig(error.to_string()))?;
    fs::write(path, payload).map_err(|error| AppError::WriteConfig(error.to_string()))?;
    Ok(())
}

#[tauri::command]
async fn sidecar_status(sidecar_url: String) -> Result<SidecarStatus, String> {
    let url = format!("{}/health", sidecar_url.trim_end_matches('/'));
    let response = reqwest::get(url)
        .await
        .map_err(|error| AppError::SidecarRequest(error.to_string()))?;
    let status = response.status();
    if !status.is_success() {
        return Ok(SidecarStatus {
            online: false,
            detail: format!("sidecar returned HTTP {status}"),
        });
    }
    let payload = response
        .json::<HealthResponse>()
        .await
        .map_err(|error| AppError::SidecarRequest(error.to_string()))?;
    Ok(SidecarStatus {
        online: payload.ok,
        detail: payload.service,
    })
}

#[tauri::command]
fn start_sidecar<R: Runtime>(
    app: tauri::AppHandle<R>,
    state: tauri::State<'_, SidecarState>,
) -> Result<SidecarStatus, String> {
    let mut child_slot = state.child.lock().map_err(|_| AppError::SidecarStateLock)?;

    if child_slot.is_some() {
        return Ok(SidecarStatus {
            online: true,
            detail: "sidecar already started".to_owned(),
        });
    }

    let command = app
        .shell()
        .sidecar("local-codex-rag-sidecar")
        .map_err(|error| AppError::SidecarProcess(error.to_string()))?;
    let (_rx, child) = command
        .spawn()
        .map_err(|error| AppError::SidecarProcess(error.to_string()))?;
    *child_slot = Some(child);
    Ok(SidecarStatus {
        online: true,
        detail: "sidecar process spawned".to_owned(),
    })
}

fn config_path<R: Runtime>(app: &tauri::AppHandle<R>) -> Result<PathBuf, AppError> {
    let dir = app
        .path()
        .app_config_dir()
        .map_err(|error| AppError::AppConfigDir(error.to_string()))?;
    Ok(dir.join("config.json"))
}

fn read_config<R: Runtime>(app: &tauri::AppHandle<R>) -> Result<AppConfig, AppError> {
    let path = config_path(app)?;
    if !path.exists() {
        return Ok(AppConfig::default());
    }
    let payload = fs::read(path).map_err(|error| AppError::ReadConfig(error.to_string()))?;
    serde_json::from_slice(&payload).map_err(|error| AppError::ReadConfig(error.to_string()))
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let builder = tauri::Builder::default()
        .manage(SidecarState::default())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_shell::init())
        .invoke_handler(tauri::generate_handler![
            read_app_config,
            save_app_config,
            sidecar_status,
            start_sidecar
        ]);

    if builder.run(tauri::generate_context!()).is_err() {
        std::process::exit(1);
    }
}
