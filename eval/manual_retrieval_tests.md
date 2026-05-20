# Manual Retrieval Tests

This document tracks a lightweight manual retrieval evaluation for RAGUS. It is not a full benchmark; it is a small inspection set for checking whether retrieval surfaces useful OCR chunks before answer generation.

## Current setup

- Dataset: 5 manually collected university PDF documents.
- Source format: scanned PDFs processed through OCR.
- Indexed corpus: 486 chunks in ChromaDB.
- Retrieval: OCR-aware chunking, `BAAI/bge-m3` embeddings, ChromaDB persistent vector store.
- Default retrieval depth: `top_k = 8`.

## Manual test cases

| # | Question | Expected behavior | Observed | Decision | Status |
|---|---|---|---|---|---|
| 1 | trường được thành lập vào năm nào | Retrieve information from `So-tay-sinh-vien-2526.pdf` around pages 5-6. | The system retrieved pages 5-6 from `So-tay-sinh-vien-2526.pdf` and answered with both historical founding information and the 1996 establishment of the current university. |  | Pass |
| 2 | sinh viên năm cuối có cần phải đăng ký đủ 14 tín chỉ để được xét học bổng không | Retrieve the scholarship regulation section mentioning that fourth-year students may have lower registered credits if they have completed enough credits and only have graduation thesis/internship/project remaining. | With `top_k=5`, the relevant exception chunk was missed. With `top_k=10`, the relevant chunk appeared around rank 7 and the answer correctly mentioned the exception for fourth-year/final-year students. | Set default retrieval `top_k` to 8 to keep the rank-7 chunk while reducing context size. | Pass after top_k adjustment |
| 3 | sinh viên chương trình đại trà được đăng ký tối thiểu và tối đa mấy tín chỉ một học kỳ? | Retrieve training regulation/student handbook chunks about credit registration limits. | The system retrieved relevant chunks from `So-tay-sinh-vien-2526.pdf` and `Quy-che-dao-tao-trinh-do-DH-2021.pdf` and answered: minimum 14 credits, maximum 25 credits, summer maximum 12 credits. |  | Pass |
| 4 | điểm rèn luyện có dùng để xét tốt nghiệp không | Retrieve relevant chunks from `Quy-che-danh-gia-DRL.pdf` discussing use of conduct score / training score. | The system retrieved related chunks from `Quy-che-danh-gia-DRL.pdf`, but may still answer conservatively if the exact statement is not present in top context. |  | Needs more inspection |

## Current findings

- `top_k=5` was sometimes too strict.
- `top_k=8` keeps the scholarship exception chunk while reducing context size versus `top_k=10`.
- OCR-aware chunking helps preserve page-local legal/policy statements.
- Retrieval quality is still affected by OCR noise and query wording.

## Known limitations

- This is not a quantitative benchmark.
- Dataset is small.
- OCR quality has not been measured.
- No reranker or hybrid search yet.
- Query paraphrases such as "năm cuối" vs "năm thứ tư" can still affect retrieval.

## Next possible improvements

- Add reranking.
- Add BM25/hybrid retrieval.
- Build a small labeled benchmark set.
- Add query expansion for Vietnamese policy synonyms.
