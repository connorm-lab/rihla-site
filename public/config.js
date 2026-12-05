const isProd = ["rihlafragrances.com.au", "www.rihlafragrances.com.au"].includes(location.hostname);

// catalogueUrl: set CATALOGUE_DOMAIN to the CloudFront distribution's *.cloudfront.net domain.
const CATALOGUE_DOMAIN = "dh9tdd43u746j.cloudfront.net";

window.RIHLA_CONFIG = isProd
  ? { enquiryUrl: "https://ejm2jkeurmikzjljplfrjcbbeu0vbjig.lambda-url.ap-southeast-2.on.aws/",
      turnstileSiteKey: "0x4AAAAAAGa9WYcCMc6py21c",
      catalogueUrl: CATALOGUE_DOMAIN && `https://${CATALOGUE_DOMAIN}/catalogue.json` }
  : { enquiryUrl: "https://g6giq2u7e72r4c7g7p5pyqzkoq0uvfie.lambda-url.ap-southeast-2.on.aws/",
      turnstileSiteKey: "1x00000000000000000000AA",
      catalogueUrl: CATALOGUE_DOMAIN && `https://${CATALOGUE_DOMAIN}/test/catalogue.json` };
