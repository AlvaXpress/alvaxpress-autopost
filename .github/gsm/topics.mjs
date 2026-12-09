// Daily fabric GSM tips. On-screen words are English; each spoken line has an English and a Hindi version.
// GSM = grams per square metre (fabric weight). AlvaX sells 180 GSM tees and crop tops, 220 GSM oversized tees and 320 GSM hoodies.
// Ranges below are typical market ranges, not lab figures. *word* is highlighted on screen.
const hook = (headline, kicker, en, hi) => ({ type: 'hook', headline, kicker, say: { en, hi } });
const pts = (title, items, en, hi, type = 'points') => ({ type, title, items: items.map(([text, icon]) => ({ text, icon })), say: { en, hi } });
const stat = (title, value, suffix, label, en, hi) => ({ type: 'stat', title, value, suffix, label, say: { en, hi } });
const vs = (title, before_label, before, after_label, after, en, hi) => ({ type: 'compare', title, before_label, before, after_label, after, say: { en, hi } });
const end = (en, hi) => ({ type: 'cta', headline: 'Follow for daily *fabric tips*', keyword: 'TIPS', say: { en, hi } });
const END = end('Follow AlvaX for a new fabric tip every day, and shop at alvax dot in.', 'हर दिन नई fabric tip के लिए AlvaX को follow करो, और alvax dot in पर shop करो।');

export const TOPICS = [
  { title: 'What does GSM mean?', tags: '#gsm #fabric #fabrictips', scenes: [
    hook('What is *GSM* on clothes?', 'Fabric tip', 'Ever seen GSM on a T-shirt and wondered what it means?', 'T-shirt पर GSM लिखा देखा है? इसका मतलब क्या है?'),
    stat('GSM = grams per square metre', '1', 'm²', 'Weigh one square metre of fabric', 'GSM means grams per square metre. Take one square metre of fabric and weigh it.', 'GSM मतलब grams per square metre। एक square metre कपड़ा तौलो, वही उसका GSM है।'),
    pts('Higher GSM means', [['Thicker fabric', 'star'], ['Heavier feel', 'target'], ['Less see-through', 'check']], 'Higher GSM means thicker, heavier fabric that is less see-through.', 'GSM जितना ज़्यादा, कपड़ा उतना मोटा, भारी और कम transparent।'),
    END] },
  { title: 'Best GSM for a T-shirt', tags: '#tshirt #gsm #tshirtsonline', scenes: [
    hook('Which *GSM* T-shirt should you buy?', 'T-shirt guide', 'Buying a T-shirt? The GSM tells you how it will feel.', 'T-shirt ले रहे हो? GSM से पता चलता है वो कैसी feel होगी।'),
    pts('T-shirt GSM guide', [['120 to 150: light, summer', 'idea'], ['160 to 180: everyday best', 'star'], ['200 to 240: heavy, premium', 'target']], '120 to 150 is light for summer. 160 to 180 is the everyday sweet spot. 200 and above feels heavy and premium.', '120 से 150 हल्की, गर्मी के लिए। 160 से 180 रोज़ के लिए सबसे बढ़िया। 200 से ऊपर भारी और premium।', 'steps'),
    stat('Our everyday tees', '180', 'GSM', 'Soft, not see-through, holds shape', 'That is why our everyday tees are 180 GSM: soft, not see-through, and they keep their shape.', 'इसीलिए हमारी everyday tees 180 GSM की हैं: soft, transparent नहीं, और shape बनी रहती है।'),
    END] },
  { title: 'Hoodie GSM', tags: '#hoodie #hoodies #gsm', scenes: [
    hook('Why a good hoodie is *300+ GSM*', 'Winter tip', 'Thin hoodies feel cheap. Here is the number to look for.', 'पतली hoodie सस्ती लगती है। ये number देखकर लो।'),
    pts('Hoodie GSM guide', [['Under 250: light layer', 'idea'], ['280 to 350: warm and cosy', 'heart'], ['350+: very heavy', 'target']], 'Under 250 is just a light layer. 280 to 350 is warm and cosy for most of India. Above 350 is very heavy.', '250 से कम बस हल्की layer है। 280 से 350 ज़्यादातर India के लिए गरम और cosy। 350 से ऊपर बहुत भारी।'),
    stat('Our hoodies', '320', 'GSM', 'Warm without being bulky', 'Our hoodies are 320 GSM, warm without feeling bulky.', 'हमारी hoodies 320 GSM की हैं, गरम पर भारी नहीं।'),
    END] },
  { title: 'Summer GSM', tags: '#summerfashion #cotton #gsm', scenes: [
    hook('Best *GSM* for Indian summer', 'Summer tip', 'Sweating in your T-shirt? Check the GSM before you buy.', 'T-shirt में पसीना आता है? खरीदने से पहले GSM देखो।'),
    pts('For hot days pick', [['Cotton, 140 to 180 GSM', 'check'], ['Light colours', 'idea'], ['Regular or loose fit', 'user']], 'For hot days, pick cotton between 140 and 180 GSM, in light colours with a relaxed fit.', 'गर्मी में 140 से 180 GSM का cotton लो, हल्के colour और ढीला fit।'),
    vs('Too light vs just right', 'UNDER 130', 'Can look see-through', '160 TO 180', 'Airy and opaque', 'Very low GSM can look see-through. 160 to 180 stays airy and still opaque.', 'बहुत कम GSM transparent लग सकता है। 160 से 180 हवादार भी है और transparent भी नहीं।'),
    END] },
  { title: 'Oversized tee GSM', tags: '#oversizedtshirt #streetwear #gsm', scenes: [
    hook('Why *oversized tees* need higher GSM', 'Streetwear tip', 'Your oversized tee looks floppy? The GSM is too low.', 'Oversized tee ढीली-ढाली लगती है? GSM कम है।'),
    vs('Same design, different GSM', '160 GSM', 'Floppy, clings to body', '220 GSM', 'Boxy, structured drape', 'At 160 GSM an oversized tee clings and flops. At 220 GSM it falls boxy and structured.', '160 GSM पर oversized tee चिपकती है। 220 GSM पर boxy और structured दिखती है।'),
    stat('Our oversized tees', '220', 'GSM', 'Heavyweight streetwear feel', 'That is why our oversized tees come in 220 GSM.', 'इसीलिए हमारी oversized tees 220 GSM में आती हैं।'),
    END] },
  { title: 'GSM for custom printing', tags: '#customtshirt #printedtshirt #dtf', scenes: [
    hook('Printing your design? Check *GSM* first', 'Custom print tip', 'Getting your own design printed? The fabric matters as much as the print.', 'अपना design print करवा रहे हो? Print जितना ही fabric भी ज़रूरी है।'),
    pts('Why 180+ GSM prints better', [['Print sits flat', 'check'], ['No show-through', 'star'], ['Less wrinkling', 'bolt']], 'On 180 GSM or more, the print sits flat, does not show through, and wrinkles less.', '180 GSM या उससे ज़्यादा पर print flat रहता है, पीछे से नहीं दिखता, और कम सिकुड़ता है।'),
    pts('Pick by use', [['Gift tee: 180 GSM', 'heart'], ['Street look: 220 GSM', 'target'], ['Winter: 320 GSM hoodie', 'star']], 'For a gift tee choose 180, for a street look 220, and for winter a 320 GSM hoodie.', 'Gift के लिए 180, street look के लिए 220, और सर्दी के लिए 320 GSM hoodie।'),
    END] },
  { title: 'Higher GSM is not always better', tags: '#fabrictips #gsm #styletips', scenes: [
    hook('Is higher *GSM* always better?', 'Myth buster', 'More GSM means better quality, right? Not always.', 'ज़्यादा GSM मतलब बेहतर quality? हमेशा नहीं।'),
    pts('It depends on use', [['Gym: light and quick-dry', 'bolt'], ['Summer: 140 to 180', 'idea'], ['Winter: 300+', 'star']], 'It depends on use. For the gym you want light and quick dry, for summer 140 to 180, and for winter 300 plus.', 'ये use पर depend करता है। Gym के लिए हल्का और जल्दी सूखने वाला, गर्मी में 140 से 180, सर्दी में 300 से ऊपर।'),
    vs('Quality also needs', 'ONLY GSM', 'Heavy but rough', 'GSM + GOOD COTTON', 'Heavy and soft', 'A heavy fabric can still feel rough. Good cotton and finishing matter too.', 'भारी कपड़ा भी खुरदरा हो सकता है। अच्छी cotton और finishing भी ज़रूरी है।'),
    END] },
  { title: 'Light test for GSM', tags: '#shoppingtips #fabric #gsm', scenes: [
    hook('No label? Try the *light test*', 'Quick check', 'No GSM on the label? Here is a ten second test.', 'Label पर GSM नहीं है? ये दस second का test करो।'),
    pts('Hold it up to light', [['Light passes easily: low GSM', 'idea'], ['Soft glow: medium GSM', 'check'], ['Barely any light: high GSM', 'star']], 'Hold one layer up to a light. If light passes easily it is low GSM. A soft glow is medium. Barely any light means high GSM.', 'एक layer को light के सामने रखो। Light आसानी से आए तो GSM कम। हल्की चमक मतलब medium। लगभग light नहीं तो GSM ज़्यादा।', 'steps'),
    pts('On AlvaX', [['GSM is in the product name', 'search'], ['Ask us on WhatsApp', 'phone']], 'On AlvaX our printed tees and hoodies show the GSM right in the name, or just ask us on WhatsApp.', 'AlvaX पर printed tees और hoodies के नाम में ही GSM लिखा है, या WhatsApp पर पूछ लो।'),
    END] },
  { title: 'Kids wear GSM', tags: '#kidswear #kidsfashion #gsm', scenes: [
    hook('Best *GSM* for kids T-shirts', 'Parents, note this', 'Parents, here is what to look for in kids T-shirts.', 'Parents, बच्चों की T-shirt में ये देखो।'),
    pts('For kids pick', [['Soft cotton', 'heart'], ['160 to 180 GSM', 'check'], ['Easy to wash', 'bolt']], 'Pick soft cotton around 160 to 180 GSM. It is gentle on skin and handles lots of washing.', '160 से 180 GSM की soft cotton लो। Skin पर नरम और बार बार धोने पर भी टिकती है।'),
    stat('Our kids tees', '180', 'GSM', 'Comfy for play, school and parties', 'Our kids tees are 180 GSM, comfy for play, school and parties.', 'हमारी kids tees 180 GSM की हैं, खेल, school और party सबके लिए comfy।'),
    END] },
  { title: 'Crop top GSM', tags: '#croptop #womenfashion #gsm', scenes: [
    hook('Why your *crop top* loses shape', 'Ladies, note this', 'Crop top curling at the hem after a few washes? Blame the GSM.', 'कुछ washes के बाद crop top का किनारा मुड़ जाता है? GSM कम है।'),
    vs('Thin vs right weight', 'UNDER 150', 'Curls and clings', '180 GSM', 'Holds its shape', 'Below 150 GSM tops curl and cling. 180 GSM holds its shape wash after wash.', '150 GSM से कम वाले tops मुड़ते और चिपकते हैं। 180 GSM हर wash के बाद shape में रहता है।'),
    pts('Style it', [['High-waist jeans', 'star'], ['Palazzo', 'heart'], ['Skirt', 'check']], 'Pair it with high waist jeans, a palazzo, or a skirt.', 'High waist jeans, palazzo या skirt के साथ पहनो।'),
    END] },
  { title: 'Saree fabrics by weight', tags: '#saree #sareelove #fabric', scenes: [
    hook('Light or heavy *saree*? Pick by weight', 'Saree tip', 'Why do some sarees flow and others stand stiff? Fabric weight.', 'कुछ sarees बहती हैं और कुछ अकड़ी रहती हैं, क्यों? Fabric का weight।'),
    pts('Light to heavy', [['Chiffon, georgette: very light', 'idea'], ['Cotton, soft silk: medium', 'check'], ['Velvet, brocade: heavy', 'star']], 'Chiffon and georgette are very light and flowy. Cotton and soft silk are medium. Velvet and brocade are heavy and rich.', 'Chiffon और georgette बहुत हल्के और flowy। Cotton और soft silk medium। Velvet और brocade भारी और rich।', 'steps'),
    pts('Pick by occasion', [['Office, daily: light', 'clock'], ['Function: medium', 'heart'], ['Wedding: heavy, rich fall', 'star']], 'For office pick light, for functions medium, and for weddings a heavier fabric gives a rich fall.', 'Office के लिए हल्का, function के लिए medium, और शादी के लिए भारी fabric सुंदर fall देता है।'),
    END] },
  { title: 'Leggings GSM', tags: '#leggings #womenswear #gsm', scenes: [
    hook('Are your *leggings* see-through?', 'Squat test', 'Do the squat test. If you can see through, the GSM is too low.', 'Squat करके देखो। अगर दिखता है, तो GSM कम है।'),
    stat('Look for', '200', '+ GSM', 'Opaque even when stretched', 'For leggings look for 200 GSM or more. They stay opaque even when stretched.', 'Leggings के लिए 200 GSM या ज़्यादा लो। खिंचने पर भी transparent नहीं होतीं।'),
    pts('Also check', [['Stretch that springs back', 'bolt'], ['Flat seams', 'check'], ['Wide waistband', 'star']], 'Also check for stretch that springs back, flat seams and a wide waistband.', 'ये भी देखो: stretch वापस आए, seams flat हों, waistband चौड़ा हो।'),
    END] },
  { title: 'Daily kurti fabrics', tags: '#kurti #kurtis #cottonkurti', scenes: [
    hook('Best fabric weight for *daily kurtis*', 'Comfort tip', 'Want a kurti you can wear all day? Choose a light, breathable fabric.', 'पूरा दिन पहनने वाली kurti चाहिए? हल्का, हवादार fabric लो।'),
    pts('For all-day comfort', [['Cotton or rayon', 'check'], ['Light to medium weight', 'idea'], ['With lining if sheer', 'star']], 'Cotton or rayon in a light to medium weight is perfect. If it is a little sheer, choose one with lining.', 'Cotton या rayon, हल्का से medium weight, perfect है। थोड़ा transparent हो तो lining वाली लो।'),
    vs('Heat test', 'HEAVY SYNTHETIC', 'Traps heat', 'LIGHT COTTON', 'Lets skin breathe', 'Heavy synthetic traps heat. Light cotton lets your skin breathe.', 'भारी synthetic गर्मी रोकता है। हल्की cotton से skin सांस लेती है।'),
    END] },
  { title: 'Gym wear weight', tags: '#gymwear #activewear #fitness', scenes: [
    hook('Best *fabric weight* for the gym', 'Fitness tip', 'Working out in a heavy cotton tee? Here is a better pick.', 'भारी cotton tee में workout करते हो? ये बेहतर है।'),
    pts('For workouts pick', [['Light, 140 to 160 GSM', 'bolt'], ['Quick-dry polyester', 'check'], ['Fitted, not tight', 'user']], 'For workouts pick light fabric around 140 to 160 GSM, quick dry polyester, fitted but not tight.', 'Workout के लिए 140 से 160 GSM का हल्का, जल्दी सूखने वाला polyester लो, fitted पर tight नहीं।'),
    vs('Sweat test', 'HEAVY COTTON', 'Soaks and sticks', 'LIGHT DRI-FIT', 'Dries fast', 'Heavy cotton soaks sweat and sticks. Light dri fit dries fast.', 'भारी cotton पसीना सोखकर चिपकता है। हल्का dri-fit जल्दी सूखता है।'),
    END] },
  { title: 'Team and event tees', tags: '#teamtshirts #eventtshirts #customtshirt', scenes: [
    hook('Ordering *team T-shirts*? Read this', 'Bulk order tip', 'Ordering T-shirts for your team, college or event? Choose the right GSM.', 'Team, college या event के लिए T-shirts order कर रहे हो? सही GSM चुनो।'),
    pts('Smart picks', [['One-day event: 160 to 180', 'clock'], ['Uniform, daily: 180', 'check'], ['Merch, premium: 220', 'star']], 'For a one day event 160 to 180 is enough. For a daily uniform go 180. For premium merch go 220.', 'एक दिन के event के लिए 160 से 180 काफी है। रोज़ की uniform के लिए 180। Premium merch के लिए 220।'),
    stat('Sweet spot', '180', 'GSM', 'Best balance of feel and price', '180 GSM is the sweet spot for feel and price.', 'Feel और price का सबसे अच्छा balance है 180 GSM।'),
    END] },
  { title: 'Custom gift tee', tags: '#giftideas #customgift #printedtshirt', scenes: [
    hook('Gifting a *custom T-shirt*?', 'Gift tip', 'Making a custom T-shirt as a gift? Do not pick the thinnest one.', 'Gift में custom T-shirt दे रहे हो? सबसे पतली मत लो।'),
    pts('Make it feel premium', [['Regular fit: 180 GSM', 'heart'], ['Oversized: 220 GSM', 'star'], ['Winter gift: 320 GSM hoodie', 'check']], 'For a regular fit choose 180 GSM, for oversized 220, and for a winter gift a 320 GSM hoodie.', 'Regular fit के लिए 180 GSM, oversized के लिए 220, और सर्दी के gift के लिए 320 GSM hoodie।'),
    pts('Design tips', [['Use a clear, large image', 'camera'], ['Check size chart', 'doc']], 'Use a clear large image for the print, and check the size chart before you order.', 'Print के लिए साफ़ बड़ी image लो, और order से पहले size chart देखो।'),
    END] },
  { title: '180 vs 220 GSM', tags: '#tshirt #oversized #gsm', scenes: [
    hook('*180* or *220* GSM?', 'Quick compare', '180 or 220 GSM? Here is the difference in ten seconds.', '180 या 220 GSM? दस second में फर्क समझो।'),
    vs('Feel and fit', '180 GSM', 'Soft, light, everyday', '220 GSM', 'Thick, structured, premium', '180 is soft and light for everyday. 220 is thick and structured, with a premium feel.', '180 soft और हल्का, रोज़ के लिए। 220 मोटा और structured, premium feel।'),
    pts('Choose 180 for', [['Summer', 'idea'], ['Regular fit', 'user'], ['Daily wear', 'clock']], 'Choose 180 for summer, regular fit and daily wear. Choose 220 for oversized streetwear.', 'गर्मी, regular fit और daily wear के लिए 180 लो। Oversized streetwear के लिए 220।'),
    END] },
  { title: 'Monsoon fabric tip', tags: '#monsoonfashion #fabrictips #cotton', scenes: [
    hook('Clothes not drying in *monsoon*?', 'Rainy day tip', 'Clothes taking forever to dry in the rains? Fabric weight is the reason.', 'बारिश में कपड़े सूखते नहीं? वजह है fabric का weight।'),
    vs('Drying time', 'HEAVY FABRIC', 'Holds water longer', 'LIGHTER FABRIC', 'Dries faster', 'Heavy fabric holds water longer. Lighter fabric dries much faster.', 'भारी कपड़ा देर तक पानी रखता है। हल्का कपड़ा जल्दी सूखता है।'),
    pts('Rainy season picks', [['140 to 180 GSM tees', 'check'], ['Quick-dry blends', 'bolt'], ['Darker shades', 'star']], 'In the rains pick 140 to 180 GSM tees, quick dry blends, and darker shades that hide splashes.', 'बारिश में 140 से 180 GSM tees, quick-dry blends और गहरे colours लो जो दाग छुपाएं।'),
    END] },
  { title: 'Winter layering', tags: '#winterfashion #hoodie #layering', scenes: [
    hook('Layer smart this *winter*', 'Winter tip', 'Want to stay warm without looking bulky? Layer by GSM.', 'भारी दिखे बिना गरम रहना है? GSM के हिसाब से layer करो।'),
    pts('Layer like this', [['Inside: 180 GSM tee', 'check'], ['Outside: 320 GSM hoodie', 'star'], ['Very cold: add a jacket', 'target']], 'Inside, a 180 GSM tee. Outside, a 320 GSM hoodie. Very cold? Add a jacket on top.', 'अंदर 180 GSM tee, ऊपर 320 GSM hoodie। बहुत ठंड हो तो ऊपर jacket।', 'steps'),
    stat('Hoodie sweet spot', '320', 'GSM', 'Warm for most Indian winters', '320 GSM is warm enough for most Indian winters.', 'ज़्यादातर Indian winters के लिए 320 GSM काफी गरम है।'),
    END] },
  { title: 'Why tees shrink and twist', tags: '#laundrytips #tshirt #fabriccare', scenes: [
    hook('Why do cheap tees *twist* after washing?', 'Care tip', 'Side seams twisting after a few washes? It is usually thin, low quality fabric.', 'कुछ washes के बाद seam घूम जाती है? अक्सर पतला, सस्ता कपड़ा होता है।'),
    pts('Buy better', [['Right GSM for the use', 'check'], ['Good cotton', 'star'], ['Proper stitching', 'target']], 'Buy the right GSM for the use, with good cotton and proper stitching.', 'Use के हिसाब से सही GSM, अच्छी cotton और पक्की silai वाली tee लो।'),
    pts('Wash smart', [['Turn inside out', 'idea'], ['Cold water', 'check'], ['Dry in shade', 'clock']], 'And wash smart: inside out, in cold water, and dry in the shade.', 'और सही धोओ: उल्टा करके, ठंडे पानी में, और छाँव में सुखाओ।'),
    END] },
  { title: 'Festive fabric weight', tags: '#lehenga #festivewear #ethnicwear', scenes: [
    hook('Why *festive wear* feels heavy', 'Festive tip', 'Why does a wedding lehenga feel so heavy? It is on purpose.', 'शादी का lehenga इतना भारी क्यों होता है? ये जानबूझकर है।'),
    pts('Heavy fabric gives', [['Rich fall and flare', 'star'], ['Holds embroidery', 'heart'], ['Royal look', 'target']], 'Heavy fabrics like velvet and brocade give a rich fall, hold embroidery well, and look royal.', 'Velvet और brocade जैसे भारी fabric सुंदर fall देते हैं, embroidery संभालते हैं, और royal दिखते हैं।'),
    vs('Pick by event', 'DAY FUNCTION', 'Lighter georgette', 'WEDDING NIGHT', 'Heavier velvet, silk', 'For a day function pick lighter georgette. For the wedding night go heavier.', 'दिन के function के लिए हल्का georgette। शादी की रात के लिए भारी fabric।'),
    END] },
  { title: 'Read the product name', tags: '#onlineshopping #shoppingtips #gsm', scenes: [
    hook('Find the *GSM* before you order', 'Shopping tip', 'Shopping T-shirts online? Find the GSM before you pay.', 'Online T-shirt ले रहे हो? Pay करने से पहले GSM देखो।'),
    pts('Where to look', [['Product name or title', 'search'], ['Description and details', 'doc'], ['Ask the seller', 'phone']], 'Look in the product name, then the description. If it is missing, ask the seller.', 'Product के नाम में देखो, फिर description में। ना मिले तो seller से पूछो।', 'steps'),
    pts('On AlvaX', [['Tees: 180 GSM', 'check'], ['Oversized: 220 GSM', 'star'], ['Hoodies: 320 GSM', 'heart']], 'On AlvaX it is in the name: 180 for tees, 220 for oversized and 320 for hoodies.', 'AlvaX पर नाम में ही लिखा है: tees 180, oversized 220, hoodies 320।'),
    END] },
  { title: 'Do not judge by photos', tags: '#onlineshopping #fabric #shoppingtips', scenes: [
    hook('Photos can *hide* thin fabric', 'Shopping tip', 'A T-shirt can look great in photos and still be paper thin.', 'Photo में T-shirt बढ़िया लगती है, पर कपड़ा पतला निकल सकता है।'),
    pts('Before you order', [['Check GSM', 'check'], ['Check fabric type', 'doc'], ['Read real reviews', 'star']], 'Before you order, check the GSM, the fabric type, and real reviews.', 'Order से पहले GSM, fabric का type, और असली reviews देखो।'),
    vs('Price trap', 'TOO CHEAP', 'Usually very low GSM', 'FAIR PRICE', 'Right weight, lasts longer', 'A very cheap tee usually means very low GSM. A fair price gets you the right weight that lasts.', 'बहुत सस्ती tee मतलब अक्सर बहुत कम GSM। सही दाम में सही weight मिलता है जो टिकता है।'),
    END] },
  { title: 'GSM and comfort for men', tags: '#mensfashion #menswear #tshirt', scenes: [
    hook('Men, pick your *tee weight* right', 'Men, note this', 'Men, the right T-shirt weight changes how you look.', 'Men, सही T-shirt weight से look बदल जाता है।'),
    pts('By body and style', [['Slim build: 180 to 220 adds shape', 'user'], ['Daily office casual: 180', 'clock'], ['Street, oversized: 220', 'star']], 'On a slim build, 180 to 220 GSM adds shape. For office casual 180 is perfect. For street style go oversized in 220.', 'पतले body पर 180 से 220 GSM shape देता है। Office casual के लिए 180 perfect। Street style के लिए 220 oversized।'),
    stat('Our men\'s tees', '180', 'GSM', 'Soft, opaque, keeps its shape', 'Our men\'s tees are 180 GSM: soft, opaque, and they keep their shape.', 'हमारी men\'s tees 180 GSM की हैं: soft, transparent नहीं, और shape बनी रहती है।'),
    END] },
  { title: 'GSM cheat sheet', tags: '#gsm #fabrictips #cheatsheet', scenes: [
    hook('Save this *GSM cheat sheet*', 'Save for later', 'Save this GSM cheat sheet for your next order.', 'अगले order के लिए ये GSM cheat sheet save कर लो।'),
    pts('Cheat sheet', [['Light tee: 140 to 160', 'idea'], ['Everyday tee: 180', 'check'], ['Oversized: 220', 'star'], ['Hoodie: 300+', 'heart']], 'Light tee 140 to 160. Everyday tee 180. Oversized 220. Hoodie 300 plus.', 'हल्की tee 140 से 160। रोज़ की tee 180। Oversized 220। Hoodie 300 से ऊपर।', 'steps'),
    END] },
];
