// Єдине місце налаштувань. Вставте дані зі свого Firebase: Параметри проєкту → Ваші застосунки → Web.
import {initializeApp} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import * as fs from "https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore.js";
import * as au from "https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";
export const firebaseConfig={apiKey:"AIzaSyCEVNc5kjPCCrMyOKPQB3ilAHycStLyv8g",authDomain:"svitlodar-new1.firebaseapp.com",projectId:"svitlodar-new1",storageBucket:"svitlodar-new1.firebasestorage.app",messagingSenderId:"519212517236",appId:"1:519212517236:web:c5583335efb8250bd58e21"};
// Контакти магазину (показуються внизу сайту й у пошуковій розмітці)
export const SHOP={name:"Світлодар",phone:"0979627914",address:"Київський майдан 3, Луцьк",email:"svitlodarlutsk@gmail.com",stores:{"АО":"Світлодар","ЛЕ":"Світлодар"},
  // Способи доставки в кошику (змініть за потреби)
  delivery:["Самовивіз з магазину (Луцьк, Київський майдан 3)","Нова пошта: у відділення","Нова пошта: у поштомат","Нова пошта: кур’єр за адресою","Укрпошта: у відділення","Інша кур’єрська служба (вкажіть у коментарі)"],
  // Способи оплати в кошику. Змініть на свої (по одному в лапках, через кому).
  payments:["Готівкою при отриманні","Накладений платіж (Нова пошта / Укрпошта)","Переказ на картку Приватбанку (менеджер надішле номер картки)","Оплата по перерахунку (рахунок-фактура)"],
  // Онлайн-оплата LiqPay: змініть на true ПІСЛЯ розгортання functions (див. README, розділ «LiqPay»)
  onlinePay:false,
  // Telegram магазину без @, наприклад "svitlodar_lutsk". Якщо порожньо, посилання відкриває чат за номером телефону
  tg:""};
const app=initializeApp(firebaseConfig);
export const db=fs.getFirestore(app),auth=au.getAuth(app);
export {fs,au};
