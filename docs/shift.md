# 通廁图 · 城市公共卫生间无障碍设施召回值班交接

上游提供公共卫生间开放通告、门宽坡度与设备实测，下游采用带开放及设施复验版号的可用位置导航结果。

未经核验设备、不具通行条件或被突发暂停的地点立即退出召回。在线计算依据为网格近场、别名查询倒数排名融合与多项无障碍设施硬门禁。

## 模块和业务规则

- 街区步行接入点。以局部网格坐标与可通行路径数维护公共地理接入点；封路作为在线硬约束。
- 公共卫生间名录。设施固定所属街区、登记门宽、坡度和空间类别。旧址注销后不能经别名召回。
- 设施可用性实测。检验单记录门净宽、拉杆与呼铃的存在情况，最新可信且未过期的验收才进入硬约束。
- 实际开放与突发暂停。开放窗须为登记设施，关闭通知对重叠窗具有优先效力，不允许迟到发布重新打开。
- 多路召回与设施导航凭证。近场与別名路并召回候选，用街区、开放和实测设施硬约束，再按倒数排名融合；版本改变在线不给出旧路线。

## 借椅单配车与随车名单

- 门宽查询只认在册公厕。退管旧址保留原登记门宽，但既不进门宽查询，也不再经别名召回；三万处退管旧址与三处在册并存时，`door-options` 报的仍是在册的那三处。
- `vehicle-rosters`（viewer）填到访时刻与两款车的门宽（`narrow_door` / `wide_door`），给出两款车各自能进的名单。名单条件是：仍在册、登记门宽够、到访时刻有效巡检的实测门宽也够（最新的已发布、未作废、未过期且合格的实测单）；只登记够、实测不够的不列。
- 两款车都能坐。宽座款要的门更宽，可它的腿托能放平，所以只要宽座还有可去处就配宽座；宽座一处都去不了才退到窄座；两款都无处可去时不发车，`reason` 报 `no_vehicle`。
- `dispatch-vehicle`（operator）按借椅单发车并固定车型、门宽与到访时刻。回执丢了只用借椅单号重试，返回同一款车、同一份名单，不重复发车；拿同一单号换了门宽或时刻则 409 `dispatch_locked`。没有可去处时 409 `no_vehicle`，不写发车记录。
- `vehicle-record`（viewer）凭原借椅单复查：车型不变，名单按这辆车当时交出的门宽重新收窄。晚到的巡检说某处到访时门更窄，该处即退出名单；最后一处也进不去时名单为空、`reason` 报 `no_facility`，仍报原车型。
- 名单查询走只读事务，不逐次提交。三万处退管旧址、三处在册时连查 40 次，第 38 快的一次也在 4 毫秒以内。


## 使用演示记录走完整班次

1. `search-access`（viewer）提交 `{"request": "req9", "x": 12, "y": 4, "minute": 22, "radius": 10, "min_door": 90, "max_slope": 0.08, "need": "rails", "query": "oak"}`。响应状态 200，核对 `{"reason": "matched"}`。
2. `save-navigation`（operator）提交 `{"request": "req9", "x": 12, "y": 4, "minute": 22, "radius": 10, "min_door": 90, "max_slope": 0.08, "need": "rails", "query": "oak"}`。响应状态 200，核对 `{"request": "req9"}`。
3. `request-record`（viewer）提交 `{"request": "req9"}`。响应状态 200，核对 `{"selected": "WC-3"}`。
4. `close-interval`（operator）提交 `{"closure": "leak", "facility": "WC-3", "begin": 20, "end": 40, "reason": "pipe repair"}`。响应状态 200，核对 `{"closure": "leak"}`。
5. `search-access`（viewer）提交 `{"request": "req9", "x": 12, "y": 4, "minute": 22, "radius": 10, "min_door": 90, "max_slope": 0.08, "need": "rails", "query": "oak"}`。响应状态 200，核对 `{"reason": "no_verified_access"}`。
6. `save-navigation`（operator）提交 `{"request": "repeat", "x": 12, "y": 4, "minute": 22, "radius": 10, "min_door": 90, "max_slope": 0.08, "need": "rails", "query": "oak"}`。响应状态 409，核对 `{"error": "no_verified_access"}`。

## 借椅单演示

1. `vehicle-rosters`（viewer）提交 `{"minute": 22, "narrow_door": 80, "wide_door": 90}`。演示库只有 WC-3 一处（登记 95、实测 93），两款车都到得了，因此 `selected` 为 `wide`，名单为 `["WC-3"]`。
2. `dispatch-vehicle`（operator）提交 `{"request": "loan-1", "minute": 22, "narrow_door": 80, "wide_door": 90}`。响应核对 `{"selected": "wide", "door": 90}`。
3. 回执丢失后只用借椅单号重试：`dispatch-vehicle`（operator）提交 `{"request": "loan-1"}`，返回同一车型，不重复发车。
4. `vehicle-record`（viewer）提交 `{"request": "loan-1"}`，车型仍为 `wide`；晚到巡检把 WC-3 的实测改成 85 厘米后，名单变为空并报 `{"reason": "no_facility"}`。

