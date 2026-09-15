# 生产门禁：唯一执行定义

五个 Skill 只引用本文，不各自定义状态或证据格式。`book-spec` 只保存设计；运行时执行细节不回写。先冻结已选方向与参考，再试制最高风险代表页，通过后扩展同类产物。用户已明确沿用方向时直接记录选择，不重复探索候选。

## 放行顺序

从工作区根执行（脚本也可使用已安装 Skill 的绝对路径）：

```powershell
python skill/verify-book/scripts/production_gate.py --book-dir app/books/<id> --stage preflight
python skill/verify-book/scripts/production_gate.py --book-dir app/books/<id> --stage generated --pages 1
# 构建接入这一页后，观察真实加载、画面、动作并听各语言样音
python skill/verify-book/scripts/production_gate.py --book-dir app/books/<id> --stage representative --pages 1 --evidence <evidence.json>
# 将上一步 JSON 输出保存为 representative-gate.json；页码按真实风险选择
python skill/verify-book/scripts/production_gate.py --book-dir app/books/<id> --stage generated --baseline <representative-gate.json>
python skill/verify-book/scripts/production_gate.py --book-dir app/books/<id> --stage integrated --evidence <evidence.json>
python skill/verify-book/scripts/quality_audit.py --book-dir app/books/<id> --json-out <static-audit.json>
python skill/verify-book/scripts/production_gate.py --book-dir app/books/<id> --stage final --evidence <evidence.json>
```

| 出口 | 允许继续 | 失败责任 |
|---|---|---|
| preflight | 仅依赖设计：选定方向、真实参考、干净正文、视觉变化、连续性和素材需求；通过才试制 | design |
| generated | 文件、哈希、来源、自检通过即可交构建，不要求预先接入；多页必须提供当前代表页通过记录 | assets |
| integrated | 构建后证据确认实际加载哈希和运行时依赖；不等于视觉通过 | build |
| representative | 最高风险页真实视口风格/动作/阅读流、每种声音语言样音通过；允许同类批量生产 | 根据失败项回 design/assets/build |
| final | 全页风格与动作、整书阅读流、声明场景、各语言听读和静态审计通过 | verify 汇总与回路 |

所有命令失败返回非零。门禁 PASS 只表示当前阶段证据结构、哈希和覆盖合格，`releaseStatus` 始终为 `NOT_EVALUATED`；最终负责人仍须真实审阅证据后决定 READY。脚本不具备视觉判断或听觉能力，不能把伪造报告识别为真。工具无法获取证据时停止对应扩展，不以文本声明代替实际检查。

`candidate → generated → integrated → verified` 是唯一生命周期。`ready` 仅作兼容展示，不作构建输入条件。生产工作清单可暂存 generated；发布的精简 manifest 只保留 integrated/verified。代表页门禁用于阻止复制未经验证的方法，不能等批量完成后补签；按单页调用也不得规避这条顺序。独立骨架准备可继续。

## 最小证据合同

以下数据写入既有文件，不新增第二份设计或动作表：

- `.dreambook/production-brief.yaml` 位于目标书籍目录；非整书范围用 `pages` 明确授权页码。final 不得超出简报范围。

- `artDirection.references`：每项 `{role, path, sha256}`，实际看过的角色/材质/构图参考，角色由本书设计决定。`selection.evidence` 为 `{path, sha256}`，指向用户选择或沿用方向的记录，不伪造模型 ID、用户批准或审阅结果。
- `asset-manifest.specSha256` 绑定设计；每项含 `id/type/path/sha256/lifecycle/artDirectionId/source/selfCheck`，`source` 包含实际 `provider/model/promptRef`。`selfCheck` 为证据文件 `{path, sha256}`；内容含 `result: PASS`、`assetSha256`、`reviewer`、`method`。完整原始证据留工作区或外部 Artifact，检查前挂载成本地文件。外部 URI 和运行 ID 保留在原记录中。
- `assets[*].pages` 可限定页面依赖；不带 pages 的 required 项按全局依赖检查。每页 `assetNeeds` 必须可解析为 manifest ID。`required: false` 不能豁免页面明确引用的素材。
- 路径按现有质量脚本解析：书籍相对路径、工作区 `app/…` 路径或本地绝对路径。公共记录另保留可迁移 URI，避免只有本机路径。

运行时/最终验收在现有 verification report 使用以下结构（JSON 或 YAML）：

```yaml
revision: actual-build-revision
specSha256: actual-spec-hash
manifestSha256: actual-manifest-hash
acceptanceScope: full-book
dependencies: # 当前加载版本；还应包含共享 helper、语言输出和时间轴等相关依赖
  - {path: story.json, sha256: actual-hash}
  - {path: scenes.js, sha256: actual-hash}
loadedAssets: # 真实浏览器加载证据，不从 manifest 复制即算通过
  - {id: asset-id, sha256: actual-loaded-hash}
staticAudit: {path: source/verification/static-audit.json, sha256: actual-hash}
checks:
  - id: visual-style # runtime-load / actions / reading-flow / listening / requiredScenarios 中的 ID
    result: PASS
    pages: [1]
    language: zh # listening 必填；其他项目按实际语言记录
    reviewer: actual-reviewer
    method: browser-viewport-comparison
    observation: 记录参考与当前页的具体比较结果，不填写笼统“风格一致”
    artifact: {path: source/verification/page-1.png, sha256: actual-hash}
```

`visual-style` 与 `actions` 必须逐页覆盖；其他声明场景按场景范围提供记录，不强制在每页重复 Quiz。`listening` 每种声音语言至少一个实际完整样音，并复听所有异常；抽样不是全量听读。代表页已确认的材质、光影、角色身份和空间表达就是后续风格比较基线；新页允许剧情所需的色彩/姿态变化，不能另起画风。设计或证据哈希变化后重验直接受影响项。

静态审计与此门禁是互补检查。设计语义、参考相似程度、点击/听读真实结果仍由审阅者判断。最终证据缺失、版本不符或失败均不能 READY；不通过时只修责任阶段和直接依赖。
