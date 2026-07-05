use std::sync::{Arc, Mutex};

use app_config::{read_config, write_config, AppConfig};
use serde::{Deserialize, Serialize};
use tauri::{Manager, RunEvent, Runtime};
use tauri_plugin_shell::{process::CommandChild, ShellExt};
use thiserror::Error;

mod app_config;

#[derive(Debug, Error)]
pub(crate) enum AppError {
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
    write_config(&app, &config).map_err(String::from)
}

#[tauri::command]
async fn sidecar_status(sidecar_url: String) -> Result<SidecarStatus, String> {
    query_sidecar_status(&sidecar_url)
        .await
        .map_err(String::from)
}

async fn query_sidecar_status(sidecar_url: &str) -> Result<SidecarStatus, AppError> {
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
async fn start_sidecar<R: Runtime>(
    app: tauri::AppHandle<R>,
    state: tauri::State<'_, SidecarState>,
) -> Result<SidecarStatus, String> {
    let config = read_config(&app).map_err(String::from)?;

    let has_child = {
        let child_slot = state.child.lock().map_err(|_| AppError::SidecarStateLock)?;
        child_slot.is_some()
    };

    if has_child {
        if let Ok(status) = query_sidecar_status(&config.sidecar_url).await {
            if status.online {
                return Ok(status);
            }
        }
        stop_sidecar_child(&state)?;
    }

    let command = app
        .shell()
        .sidecar("local-codex-rag-sidecar")
        .map_err(|error| AppError::SidecarProcess(error.to_string()))?;
    let (_rx, child) = command
        .spawn()
        .map_err(|error| AppError::SidecarProcess(error.to_string()))?;
    let mut child_slot = state.child.lock().map_err(|_| AppError::SidecarStateLock)?;
    *child_slot = Some(child);
    Ok(SidecarStatus {
        online: true,
        detail: "sidecar process spawned".to_owned(),
    })
}

fn stop_sidecar_child(state: &SidecarState) -> Result<bool, AppError> {
    let child = {
        let mut child_slot = state.child.lock().map_err(|_| AppError::SidecarStateLock)?;
        child_slot.take()
    };
    if let Some(child) = child {
        let _ = child.kill();
        return Ok(true);
    }
    Ok(false)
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

    match builder.build(tauri::generate_context!()) {
        Ok(app) => app.run(|app_handle, event| {
            if let RunEvent::Exit = event {
                let state = app_handle.state::<SidecarState>();
                let _ = stop_sidecar_child(&state);
            }
        }),
        Err(_) => std::process::exit(1),
    }
}

#[cfg(test)]
mod tests {
    use super::{stop_sidecar_child, SidecarState};

    #[test]
    fn stop_sidecar_child_reports_false_when_empty() {
        let state = SidecarState::default();

        let stopped = stop_sidecar_child(&state);

        assert!(matches!(stopped, Ok(false)));
    }
}
