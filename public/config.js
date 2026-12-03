const isProd = ["rihlafragrances.com.au", "www.rihlafragrances.com.au"].includes(location.hostname);

window.RIHLA_CONFIG = isProd
  ? { enquiryUrl: "https://ejm2jkeurmikzjljplfrjcbbeu0vbjig.lambda-url.ap-southeast-2.on.aws/",
      turnstileSiteKey: "0x4AAAAAAGa9WYcCMc6py21c" }
  : { enquiryUrl: "https://g6giq2u7e72r4c7g7p5pyqzkoq0uvfie.lambda-url.ap-southeast-2.on.aws/",
      turnstileSiteKey: "1x00000000000000000000AA" };