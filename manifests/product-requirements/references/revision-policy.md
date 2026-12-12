# 修订和恢复

以下从项目根执行，T 指向 rules/product-requirements/scripts，D 为项目内工作稿。可用 --root 指定产品目录（默认 product），文档参数相对该目录。每份文档按相对路径独立编号，移名先保留原路径记录。

```sh
T=rules/product-requirements/scripts
D=documents/prd.md
python3 "$T/revisions.py" save "$D" --note "首次整理，依据访谈 I-01"
python3 "$T/revisions.py" list "$D"
python3 "$T/revisions.py" show "$D" v1.0
python3 "$T/revisions.py" diff "$D" v1.0 current
python3 "$T/revisions.py" restore "$D" v1.0 --note "撤销本轮修订，决定 D-03"
```

初稿 v1.0；每轮重要反馈、评审或交接 save，注明原因、反馈来源和决定编号；方向或范围重定加 --major，纯措辞可暂留工作稿。无内容变化不重复保存。list 显示工作稿是否与最后快照不同；开始修订时记下工作稿摘要，写回前重新核对，发现外部编辑先合并，不用旧稿覆盖。多人协作恢复时把 list 的摘要传给 --expected，并暂停其他写入。

diff 给出行差异；面向业务读者另按需求编号说明变化、原因、影响、是否需要重新确认。恢复前自动保存未入库的内容，恢复后另存新版本并重审，原快照不改。恢复中断先用 list 和 show 核实保存状态，必要时从保护版本恢复；锁文件遗留时先确认没有进程操作。恢复仅作用于选定文档，不是安装回滚。
