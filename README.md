# 通廁图 · 城市公共卫生间无障碍设施召回

公共卫生间开放通告、门宽坡度与设备实测经在线校验后生成带开放及设施复验版号的可用位置导航结果。主要处理未经核验设备、不具通行条件或被突发暂停的地点立即退出召回。

## 启动和演示

```sh
python3 -m app demo
python3 -m app seed
python3 -m app commands --role operator
python3 -m app call search-access --role viewer --body '{"request":"req9","x":12,"y":4,"minute":22,"radius":10,"min_door":90,"max_slope":0.08,"need":"rails","query":"oak"}'
python3 -m unittest -q
```

Docker 启动使用 `docker compose up -d --build --wait`。Gateway 监听 `http://127.0.0.1:19912`，可用 `GET /health` 探测。`SERVICE_PORT` 可覆盖端口，`SERVICE_DATABASE` 可覆盖本地 SQLite 路径。`./data/service.sqlite3` 为默认本地文件。结束时运行 `docker compose down`；仅需清除本地状态时追加 `-v`。

HTTP 先 `POST /session` 取得短期令牌，然后将 JSON 发送给 `POST /commands/<命令>`。角色和本地演示口令对应 `admin/admin-demo`、`operator/operator-demo`、`viewer/viewer-demo`。详细 HTTP 协议见 [接口说明](docs/http.md)，通用配置见 [.env.example](.env.example)。

## 业务操作

- 三角色均可用 `block-record`、`district-grid`、`path-inventory`、`reachable-columns`、`crossing-rows`、`multiple-paths`、`facility-record`、`block-facilities`、`door-options`、`slope-options`、`category-access`、`alias-search`、`inspection-record`、`facility-checks`、`wide-measurements`、`alarm-inspections`、`check-coverage`、`opening-record`、`daily-hours`、`nearby-hours`、`planned-duration`、`request-record`、`requests-nearby`、`navigation-history`、`search-access`、`vehicle-rosters`、`vehicle-record`。
- 操作员和管理员可用 `closed-crossings`、`register-facility`、`retired-locations`、`report-inspection`、`discarded-checks`、`failed-checks`、`announce-opening`、`source-notices`、`cancelled-hours`、`shutdown-notices`、`close-interval`、`save-navigation`、`equipment-demand`、`rechecked-navigation`、`request-opening-proofs`、`dispatch-vehicle`。
- 管理员专用 `register-block`、`close-crossing`、`retire-facility`、`void-inspection`、`cancel-opening`。

`door-options` 只列仍在册的公厕：退管旧址再宽的临时门也不会占满结果或挤掉真正的在册地点。`dispatch-vehicle` 为一张借椅单配一款车（宽座可达即优先宽座，否则窄座），随车名单由 `vehicle-record` 按交车时的车型与门宽重新计算；借椅单号重试不重复发车。


[值班交接](docs/shift.md)列出工作流、业务规则和故障分支。实例数据放在 `fixtures/day.json`，业务处理位于 `domain/`，`runtime/` 提供本地 HTTP、授权、审计与 SQLite WAL，`tests/` 包含回归测试。

## 运行环境

使用 Python 3.11.2 标准库及 SQLite WAL。Compose 启动 API、Gateway、Worker、存储健康检查和审计五个服务，共用名为 `state` 的持久化卷。自带 `unittest` 测试套件，也可用环境已有的 `pytest -q` 执行。许可见 [MIT LICENSE](LICENSE)。
