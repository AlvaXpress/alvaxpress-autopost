// Daily women's ethnic-wear style tips (desmon 19 Dec 2026: "do whatever you want, meet the target" -> original, saveable
// how-to content instead of only catalogue photos). On-screen words are English; each spoken line has English + Hindi.
// General, well-known styling/care advice only. *word* is highlighted on screen.
const hook = (headline, kicker, en, hi) => ({ type: 'hook', headline, kicker, say: { en, hi } });
const pts = (title, items, en, hi, type = 'points') => ({ type, title, items: items.map(([text, icon]) => ({ text, icon })), say: { en, hi } });
const vs = (title, before_label, before, after_label, after, en, hi) => ({ type: 'compare', title, before_label, before, after_label, after, say: { en, hi } });
const END = { type: 'cta', headline: 'Follow for daily *style tips*', keyword: 'TIPS', say: { en: 'Save this, follow alvax dot in for a new style tip every day, and shop at alvax dot in.', hi: 'इसे save करो, रोज़ नई style tip के लिए alvax dot in को follow करो, और shop करो alvax dot in पर।' } };

export const TOPICS = [
  { title: 'Wedding guest outfit rules', tags: '#weddingguestoutfit #weddingseason #ethnicwear', scenes: [
    hook('Going to a *wedding*? Read this first', 'Wedding season', 'Wedding invite this season? Three rules before you pick your outfit.', 'इस season wedding में जा रहे हो? Outfit चुनने से पहले ये तीन rules।'),
    pts('Wedding guest rules', [['Skip full red, it is the bride\'s colour', 'heart'], ['Day function: light, pastel shades', 'idea'], ['Night function: jewel tones, more shine', 'star']], 'Skip head to toe red, that is usually the bride\'s colour. Go pastel for day functions, and rich jewel tones for the night.', 'पूरा red मत पहनो, वो अक्सर दुल्हन का colour होता है। दिन के function में pastel, रात में गहरे rich colours।'),
    pts('Easy upgrades', [['One statement jewellery piece', 'star'], ['Matching potli or clutch', 'check'], ['Comfortable heels for dancing', 'bolt']], 'Add one statement jewellery piece, a matching potli, and heels you can actually dance in.', 'एक statement jewellery, matching potli, और ऐसी heels जिनमें dance कर सको।'),
    END] },
  { title: 'Georgette vs Chiffon', tags: '#georgette #chiffon #sareelove', scenes: [
    hook('*Georgette* or *chiffon*? Know the difference', 'Fabric tip', 'Georgette and chiffon look similar, but they wear very differently.', 'Georgette और chiffon एक जैसे दिखते हैं, पर पहनने में बहुत अलग हैं।'),
    vs('Feel and fall', 'GEORGETTE', 'Grainy, a bit heavier, flows', 'CHIFFON', 'Very light, sheer, floaty', 'Georgette feels slightly grainy and heavier, so it falls beautifully. Chiffon is very light, sheer and floaty.', 'Georgette थोड़ा दानेदार और भारी होता है, इसलिए fall बढ़िया आता है। Chiffon बहुत हल्का, पारदर्शी और उड़ने वाला।'),
    pts('Pick georgette for', [['Embroidered sarees and gowns', 'star'], ['Long functions, fewer wrinkles', 'clock'], ['A fuller, graceful drape', 'heart']], 'Pick georgette for embroidery, long functions with fewer wrinkles, and a graceful drape.', 'Embroidery, लंबे function और सुंदर drape के लिए georgette लो, इसमें सिलवटें कम आती हैं।'),
    END] },
  { title: 'How to care for silk', tags: '#silksaree #sareecare #silk', scenes: [
    hook('Your *silk* saree can last 20 years', 'Care tip', 'Want your silk saree to last for years? Do these things.', 'Silk साड़ी सालों चलानी है? ये बातें याद रखो।'),
    pts('Do this', [['Dry clean the first few times', 'check'], ['Air it out after every wear', 'idea'], ['Wrap in a soft cotton cloth', 'heart']], 'Dry clean it the first few times, air it out after every wear, and store it wrapped in soft cotton.', 'पहले कुछ बार dry clean कराओ, हर बार पहनने के बाद हवा लगाओ, और सूती कपड़े में लपेटकर रखो।'),
    pts('Avoid this', [['Plastic covers, silk needs air', 'target'], ['Spraying perfume on the fabric', 'bolt'], ['Hanging it for months, refold it', 'clock']], 'Avoid plastic covers, never spray perfume on it, and refold it every few months so the folds do not tear.', 'Plastic cover मत use करो, perfume सीधे कपड़े पर मत डालो, और कुछ महीनों में fold बदलते रहो ताकि fold से न फटे।'),
    END] },
  { title: 'Anarkali for your body type', tags: '#anarkali #anarkalisuit #stylingtips', scenes: [
    hook('Does an *Anarkali* suit everyone?', 'Styling tip', 'Anarkali suits almost every body type, if you pick the right one.', 'Anarkali लगभग हर body type पर अच्छी लगती है, बस सही वाली चुनो।'),
    pts('Pick it right', [['Petite: ankle length, small prints', 'user'], ['Tall: floor length, big flare', 'star'], ['Curvy: dark shades, V neck', 'heart']], 'Petite? Go ankle length with small prints. Tall? Floor length with a big flare. Curvy? Darker shades and a V neck.', 'Height कम है तो ankle length और छोटे prints। लंबी हो तो floor length, बड़ा flare। Curvy हो तो गहरे colour और V neck।'),
    pts('Finish the look', [['Light dupatta on one shoulder', 'idea'], ['Juttis or block heels', 'check'], ['Jhumkas, skip the necklace', 'star']], 'Keep the dupatta light on one shoulder, add juttis or block heels, and let jhumkas do the talking.', 'Dupatta एक कंधे पर हल्का रखो, juttis या block heels पहनो, और jhumkas ही काफी हैं।'),
    END] },
  { title: '3 ways to style a dupatta', tags: '#dupatta #dupattastyle #kurtaset', scenes: [
    hook('3 *dupatta* styles in 30 seconds', 'Quick style', 'Same kurta set, three different looks. It is all in the dupatta.', 'एक ही kurta set, तीन अलग look। सब dupatta का कमाल है।'),
    pts('Try these', [['One shoulder, pinned: neat for office', 'check'], ['Both shoulders, open: classic', 'star'], ['Cape style over the back: party', 'bolt']], 'One shoulder and pinned for a neat office look. Open on both shoulders for classic. Over the back like a cape for a party.', 'Office के लिए एक कंधे पर pin करो। Classic look के लिए दोनों कंधों पर खुला। Party के लिए पीछे cape जैसा।', 'steps'),
    END] },
  { title: 'Saree for beginners', tags: '#sareedraping #saree #sareelove', scenes: [
    hook('First time wearing a *saree*?', 'Beginner tip', 'First time in a saree? These tips make it easy.', 'पहली बार साड़ी पहन रही हो? ये tips आसान बना देंगी।'),
    pts('Start easy', [['Pick georgette or crepe, not stiff silk', 'check'], ['Wear the heels before draping', 'idea'], ['5 to 7 pleats is enough', 'target']], 'Start with georgette or crepe, not stiff silk. Put on your heels before draping, and five to seven pleats are enough.', 'शुरुआत georgette या crepe से करो, कड़क silk से नहीं। Drape से पहले heels पहन लो, और पाँच से सात pleats काफ़ी हैं।', 'steps'),
    pts('Keep it in place', [['Safety pin pleats at the waist', 'check'], ['Pin the pallu at the shoulder', 'star'], ['Tuck the petticoat tight', 'bolt']], 'Pin the pleats at the waist, pin the pallu at the shoulder, and keep the petticoat tied tight.', 'Pleats को कमर पर pin करो, pallu कंधे पर pin करो, और petticoat कसकर बाँधो।'),
    END] },
  { title: 'Colours that suit Indian skin', tags: '#colourtips #ethnicwear #indianfashion', scenes: [
    hook('Which *colours* suit you best?', 'Colour tip', 'Not sure which colour suits you? Check your wrist veins.', 'कौन सा colour suit करेगा, confused हो? अपनी कलाई की नसें देखो।'),
    vs('Wrist vein test', 'GREENISH', 'Warm: mustard, rust, olive, coral', 'BLUISH', 'Cool: emerald, royal blue, wine, pink', 'Greenish veins mean warm undertones: mustard, rust, olive and coral glow on you. Bluish veins mean cool: emerald, royal blue, wine and pink.', 'नसें हरी दिखें तो warm undertone: mustard, rust, olive, coral। नीली दिखें तो cool: emerald, royal blue, wine, pink।'),
    pts('Safe for everyone', [['Maroon', 'heart'], ['Bottle green', 'star'], ['Off white with gold', 'check']], 'And these suit almost everyone: maroon, bottle green, and off white with gold.', 'और ये लगभग सब पर अच्छे लगते हैं: maroon, bottle green, और golden के साथ off white।'),
    END] },
  { title: 'Kurta set fit check', tags: '#kurtaset #kurti #officewear', scenes: [
    hook('Is your *kurta* the right fit?', 'Fit check', 'Three quick checks before you buy a kurta set.', 'Kurta set लेने से पहले ये तीन quick checks।'),
    pts('Check these', [['Shoulder seam sits on your shoulder', 'check'], ['No pulling across the bust', 'target'], ['Side slits do not open up', 'search']], 'The shoulder seam should sit right on your shoulder, nothing should pull across the bust, and the side slits should stay closed.', 'Shoulder की silai कंधे पर ही बैठे, छाती पर खिंचाव न हो, और side slits खुलें नहीं।', 'steps'),
    pts('Size tip', [['Between sizes? Go one up', 'idea'], ['Check the size chart in inches', 'doc'], ['Palazzo length: just touching the floor', 'star']], 'Between two sizes? Go one up. Always check the size chart, and keep palazzo length just touching the floor.', 'दो sizes के बीच हो तो एक बड़ा लो। Size chart ज़रूर देखो, और palazzo की length बस ज़मीन छूती हुई।'),
    END] },
  { title: 'Festive look on a budget', tags: '#festivewear #festivelook #ethniclook', scenes: [
    hook('Look *expensive* on a budget', 'Festive tip', 'Want a rich festive look without spending a lot? Try this.', 'कम खर्च में rich festive look चाहिए? ये करो।'),
    pts('Small changes, big look', [['Steam or iron, crisp looks rich', 'check'], ['One rich colour, head to toe', 'star'], ['Contrast blouse or dupatta', 'heart']], 'A crisp, ironed outfit always looks richer. Pick one rich colour head to toe, then add a contrast blouse or dupatta.', 'Press किया हुआ outfit हमेशा महँगा दिखता है। एक rich colour ऊपर से नीचे, फिर contrast blouse या dupatta।'),
    pts('Accessories', [['Gold jhumkas', 'star'], ['A bindi', 'heart'], ['Bangles on one hand', 'check']], 'Finish with gold jhumkas, a small bindi, and bangles on one hand.', 'आखिर में golden jhumkas, छोटी bindi, और एक हाथ में चूड़ियाँ।'),
    END] },
  { title: 'Lehenga mistakes to avoid', tags: '#lehenga #lehengacholi #bridesmaid', scenes: [
    hook('5 *lehenga* mistakes everyone makes', 'Avoid this', 'Buying a lehenga? Do not make these mistakes.', 'Lehenga ले रही हो? ये गलतियाँ मत करना।'),
    pts('Avoid', [['Too heavy to dance in', 'bolt'], ['Wrong length with your heels', 'target'], ['Ignoring the blouse fit', 'user'], ['Too much jewellery on heavy work', 'star'], ['Trying it on only once', 'clock']], 'Too heavy to dance in, wrong length for your heels, a badly fitted blouse, too much jewellery on heavy work, and trying it on only once.', 'इतना भारी कि dance न हो सके, heels के हिसाब से गलत length, blouse की fitting पर ध्यान न देना, भारी काम पर ज़्यादा jewellery, और सिर्फ़ एक बार trial।'),
    END] },
];
