# 口癖词与口水词词典

`hard_filler` 是强遮罩候选。保留它们通常会让输出显得水：

- 嗯
- 啊
- 呃
- 额
- 呃呃
- 嗯嗯
- 对吧
- 对不对
- 是吧
- 你知道吧
- 就是说
- 怎么说呢

单字 `额` 只在独立口癖场景中遮罩；不要把 `总额`、`金额`、`份额`、`名额` 里的 `额` 当成口水词。

`soft_filler` 是弱遮罩候选。只有在不破坏语义时处理：

- 然后
- 其实
- 所以说
- 那么
- 这个
- 那个
- 我觉得
- 大家可以看到
- 我跟你讲
- 说白了
- 某种程度上

`repeat_filler` 是重复口癖候选：

- 对对对
- 是是是
- 好好好
- 来来来
- 这个这个
- 那个那个

## 用户自定义词库

用户可以提供本地词库文件，或维护 `assets/custom-fillers.txt`。脚本只读取纯文本行或 Markdown bullet 行：

```text
说实话
坦白讲
兄弟们
```

使用方式：

```bash
python3 <skill_dir>/scripts/slice_arranger.py parse <input.txt> --filler-file <custom-fillers.txt>
python3 <skill_dir>/scripts/slice_arranger.py validate <input.txt> <output.txt> --filler-file <custom-fillers.txt>
```
