# Article audio

Makes "Listen to this article" recordings for the English articles on drakifkhan.com and therationalistmag.com.

Every three hours a GitHub Actions job asks the site which articles have no recording yet, reads them aloud with the open-source [Kokoro](https://github.com/hexgrad/kokoro) voice `af_heart`, and saves the MP3 files in the release called "audio". The site's own plugin (`plugin/akif-listen.zip`) collects them from there. No passwords or keys are used.

If a name is pronounced wrongly, add it to the `SAY` list in `speech.py`.
