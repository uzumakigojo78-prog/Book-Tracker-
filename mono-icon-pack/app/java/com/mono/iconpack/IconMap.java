package com.mono.iconpack;

import android.content.Context;
import android.content.res.XmlResourceParser;

import org.xmlpull.v1.XmlPullParser;

import java.util.Calendar;
import java.util.HashMap;
import java.util.Map;

/** Reads appfilter.xml: which app gets which icon. */
final class IconMap {
    private final Map<String, String> icons = new HashMap<>();

    static IconMap load(Context context) throws Exception {
        IconMap map = new IconMap();
        int today = Calendar.getInstance().get(Calendar.DAY_OF_MONTH);
        Map<String, String> calendars = new HashMap<>();
        XmlResourceParser xml = context.getResources().getXml(R.xml.appfilter);
        try {
            for (int e = xml.next(); e != XmlPullParser.END_DOCUMENT; e = xml.next()) {
                if (e != XmlPullParser.START_TAG) continue;
                String component = xml.getAttributeValue(null, "component");
                if ("item".equals(xml.getName())) {
                    map.icons.put(component, xml.getAttributeValue(null, "drawable"));
                } else if ("calendar".equals(xml.getName())) {
                    calendars.put(component, xml.getAttributeValue(null, "prefix") + today);
                }
            }
        } finally {
            xml.close();
        }
        map.icons.putAll(calendars); // a live date beats the fixed icon
        return map;
    }

    /** Drawable name for an app's launch screen, or null if there is no icon for it. */
    String find(String packageName, String activityName) {
        return icons.get("ComponentInfo{" + packageName + "/" + activityName + "}");
    }
}
